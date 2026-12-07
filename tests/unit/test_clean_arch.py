"""Unit tests for clean architecture scaffolding."""

import pytest

from fship.errors import ValidationError
from fship.operations.clean_arch import create_clean, pascal, validate_name


def _project(tmp_path):
    (tmp_path / "pubspec.yaml").write_text("name: demo_app\n")
    return tmp_path


def test_pascal():
    assert pascal("user_profile") == "UserProfile"


@pytest.mark.parametrize("bad", ["../x", "Home", "a b", "1x", ""])
def test_invalid_names(bad):
    with pytest.raises(ValidationError):
        validate_name(bad)


def test_feature_writes_all_layers(tmp_path):
    root = _project(tmp_path)
    written = create_clean("feature", "home", root=root)
    assert len(written) == 8
    base = root / "lib/features/home"
    assert (base / "domain/usecases/get_home_usecase.dart").exists()
    assert (base / "data/repositories/home_repository_impl.dart").exists()
    assert (base / "presentation/views/home_view.dart").exists()


def test_view_only_and_no_overwrite(tmp_path):
    root = _project(tmp_path)
    assert len(create_clean("view", "home", root=root)) == 1
    view = root / "lib/features/home/presentation/views/home_view.dart"
    view.write_text("custom")
    assert create_clean("view", "home", root=root) == []
    assert view.read_text() == "custom"
    assert len(create_clean("view", "home", force=True, root=root)) == 1


def test_unknown_kind(tmp_path):
    with pytest.raises(ValidationError):
        create_clean("nope", "home", root=_project(tmp_path))


def test_widget_has_own_controller(tmp_path):
    from fship.operations.clean_arch import create_widget

    root = _project(tmp_path)
    shared = create_widget("price_tag", root=root)
    folder = root / "lib/core/widgets/price_tag"
    assert shared == [folder / "price_tag.dart", folder / "price_tag_controller.dart"]
    assert "GetBuilder<PriceTagController>" in shared[0].read_text()
    assert "import 'price_tag_controller.dart';" in shared[0].read_text()
    assert "class PriceTagController extends GetxController" in shared[1].read_text()

    scoped = create_widget("price_tag", "cart", root=root)
    assert scoped[0] == root / "lib/features/cart/presentation/widgets/price_tag/price_tag.dart"
    assert create_widget("price_tag", "cart", root=root) == []
    assert len(create_widget("price_tag", "cart", force=True, root=root)) == 2
    with pytest.raises(ValidationError):
        create_widget("../x", root=root)
