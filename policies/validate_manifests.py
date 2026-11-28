#!/usr/bin/env python3
import argparse
from collections.abc import Mapping
from pathlib import Path
import sys

import yaml


def manifest_files(path: Path):
    if path.is_file():
        return [path]
    if path.is_dir():
        return sorted(path.glob("*.yaml")) + sorted(path.glob("*.yml"))
    raise ValueError(f"manifest path does not exist: {path}")


def require(condition, message, errors):
    if not condition:
        errors.append(message)


def validate_manifest(document, errors):
    if not isinstance(document, Mapping):
        errors.append("Manifest document must be a YAML mapping")
        return

    kind = document.get("kind")
    metadata = document.get("metadata")
    if not isinstance(metadata, Mapping):
        metadata = {}
    name = metadata.get("name", "<unnamed>")

    if kind == "Deployment":
        spec = document.get("spec") or {}
        template = spec.get("template") or {}
        pod_spec = template.get("spec") or {}

        selector = spec.get("selector") or {}
        selector_labels = selector.get("matchLabels") or {}
        template_metadata = template.get("metadata") or {}
        template_labels = template_metadata.get("labels") or {}
        require(
            isinstance(selector_labels, Mapping)
            and isinstance(template_labels, Mapping)
            and bool(selector_labels)
            and all(template_labels.get(key) == value for key, value in selector_labels.items()),
            f"Deployment/{name}: selector matchLabels must match pod template labels",
            errors,
        )

        require(
            pod_spec.get("terminationGracePeriodSeconds") == 30,
            f"Deployment/{name}: terminationGracePeriodSeconds must be 30",
            errors,
        )

        pod_security = pod_spec.get("securityContext") or {}
        require(
            pod_security.get("runAsNonRoot") is True,
            f"Deployment/{name}: pod runAsNonRoot must be true",
            errors,
        )
        require(
            isinstance(pod_security.get("runAsUser"), int)
            and pod_security["runAsUser"] > 0,
            f"Deployment/{name}: pod runAsUser must be a numeric non-root UID",
            errors,
        )

        containers = pod_spec.get("containers") or []
        require(bool(containers), f"Deployment/{name}: at least one container is required", errors)
        for container in containers:
            container_name = container.get("name", "<unnamed>")
            prefix = f"Deployment/{name}/container/{container_name}"

            lifecycle = container.get("lifecycle") or {}
            require(
                not isinstance(lifecycle, Mapping) or "preStop" not in lifecycle,
                f"{prefix}: preStop hook must not be configured",
                errors,
            )

            require(
                isinstance(container.get("image"), str) and ":" in container["image"],
                f"{prefix}: image tag must be configured",
                errors,
            )

            security = container.get("securityContext") or {}
            require(
                security.get("allowPrivilegeEscalation") is False,
                f"{prefix}: allowPrivilegeEscalation must be false",
                errors,
            )
            require(
                security.get("runAsNonRoot") is True,
                f"{prefix}: runAsNonRoot must be true",
                errors,
            )
            capabilities = security.get("capabilities") or {}
            require(
                set(capabilities.get("drop") or []) >= {"ALL"},
                f"{prefix}: capabilities must drop ALL",
                errors,
            )

            resources = container.get("resources") or {}
            requests = resources.get("requests") or {}
            limits = resources.get("limits") or {}
            require(
                bool(requests.get("cpu")) and bool(requests.get("memory")),
                f"{prefix}: CPU and memory requests are required",
                errors,
            )
            require(
                bool(limits.get("cpu")) and bool(limits.get("memory")),
                f"{prefix}: CPU and memory limits are required",
                errors,
            )

            for probe_name in ("livenessProbe", "readinessProbe"):
                probe = container.get(probe_name) or {}
                http_probe = probe.get("httpGet") or {}
                require(
                    http_probe.get("path") == "/health",
                    f"{prefix}: {probe_name} must use GET /health",
                    errors,
                )
                require(
                    http_probe.get("port") == 8000,
                    f"{prefix}: {probe_name} must use port 8000",
                    errors,
                )

    if kind == "Service":
        service_spec = document.get("spec") or {}
        ports = service_spec.get("ports") or []
        require(
            any(port.get("port") == 80 and port.get("targetPort") == 8000 for port in ports),
            f"Service/{name}: port 80 must target port 8000",
            errors,
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("path", nargs="+", type=Path)
    args = parser.parse_args()

    errors = []
    documents = []
    files_found = []
    for path in args.path:
        try:
            files = manifest_files(path)
        except ValueError as error:
            errors.append(str(error))
            continue

        files_found.extend(files)
        for file in files:
            try:
                with file.open("r", encoding="utf-8") as stream:
                    for document in yaml.safe_load_all(stream):
                        if document:
                            documents.append(document)
            except (OSError, yaml.YAMLError) as error:
                errors.append(f"{file}: {error}")

    if not files_found:
        errors.append("No Kubernetes manifest files found")
    elif not documents:
        errors.append("No Kubernetes manifests found")

    for document in documents:
        validate_manifest(document, errors)

    if errors:
        print("Manifest policy validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print(f"Manifest policy validation passed: {len(documents)} document(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
