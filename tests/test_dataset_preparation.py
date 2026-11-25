from pathlib import Path

import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("PIL")
pytest.importorskip("yaml")

from importlib.util import module_from_spec, spec_from_file_location  # noqa: E402

SCRIPTS = Path(__file__).resolve().parents[1] / "ml/datasets/scripts"


@pytest.fixture
def pipeline(monkeypatch):
    import sys

    monkeypatch.syspath_prepend(str(SCRIPTS))
    spec = spec_from_file_location("vigilon_dataset_validate", SCRIPTS / "validate.py")
    module = module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    return module


def test_box_conversion_and_validation(pipeline):
    assert pipeline.parse_yolo(pipeline.xyxy_to_yolo([(0, 10, 20, 50, 60)], (100, 100)), 1) == (
        (0, 0.3, 0.4, 0.4, 0.4),
    )
    for line in ("0 nan 0.5 0.1 0.1", "0 0 0.5 1 0.1", "2 0.5 0.5 0.1 0.1"):
        with pytest.raises(ValueError):
            pipeline.parse_yolo(line, 1)


def test_duplicate_groups_are_transitive_and_conflicts_excluded(pipeline):
    def sample(uid, exact, group, perceptual, label=()):
        return pipeline.Sample(
            pipeline.Source(uid, b"", "", (group,), "fixture"),
            uid,
            exact,
            perceptual,
            perceptual,
            label,
            ".jpg",
        )

    fixtures = [
        sample("a", "same", "camera-a", 1),
        sample("b", "same", "camera-b", 1),
        sample("c", "different", "camera-c", 3),
        sample("d", "conflict", "camera-d", (1 << 64) - 1, ((0, 0.5, 0.5, 0.1, 0.1),)),
        sample("e", "conflict", "camera-e", (1 << 64) - 1),
    ]
    kept, groups, removed, conflicts, near = pipeline.cluster(fixtures)
    assert [sample.token for sample in kept] == ["a", "c"]
    assert (removed, conflicts, near) == (1, 2, 1)
    assert len({groups.root("capture:camera-" + key) for key in "abc"}) == 1
    assert len(pipeline.split_groups(kept, groups, 613)) == 1


def test_corrupt_image_is_rejected(pipeline):
    with pytest.raises(OSError):
        pipeline.check_image(b"corrupt")
