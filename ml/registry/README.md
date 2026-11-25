# Model registry

[Pretrained models](pretrained.json) is the pinned runtime catalogue. It is separate from [custom VIGILON models](models.json), which has zero trained entries. See the [model registry](../../MODEL_REGISTRY.md) for licensing, device support, measured performance, and candidate limitations.

Use [schema.json](schema.json) for a future custom artifact. Record the immutable artifact URI and the SHA-256 of its actual bytes. PostgreSQL stores application model references in `model_versions`.
