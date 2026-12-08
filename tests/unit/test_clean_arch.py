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


def test_view_has_own_controller_and_no_overwrite(tmp_path):
    root = _project(tmp_path)
    written = create_clean("view", "home", root=root)
    assert len(written) == 3
    base = root / "lib/features/home/presentation"
    assert (base / "controllers/home_controller.dart").exists()
    assert (base / "bindings/home_binding.dart").exists()
    controller = (base / "controllers/home_controller.dart").read_text()
    assert "class HomeController extends GetxController" in controller
    assert "usecase" not in controller.lower()
    view = base / "views/home_view.dart"
    view.write_text("custom")
    assert create_clean("view", "home", root=root) == []
    assert view.read_text() == "custom"
    assert len(create_clean("view", "home", force=True, root=root)) == 3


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


ROUTES = """import 'package:get/get.dart';

import 'package:demo_app/features/home/presentation/views/home_view.dart';

class AppPages {
  static final routes = [
    GetPage(
      name: '/home',
      page: () => const HomeView(),
    ),
  ];
}
"""


def test_register_route(tmp_path):
    from fship.operations.clean_arch import register_route

    root = _project(tmp_path)
    assert register_route("price", root) == "not-found"
    routes = root / "lib/app/routes/app_pages.dart"
    routes.parent.mkdir(parents=True)
    routes.write_text(ROUTES)
    assert register_route("price", root) == "added"
    text = routes.read_text()
    assert "name: '/price'," in text and "binding: PriceBinding()," in text
    assert "import 'package:demo_app/features/price/presentation/views/price_view.dart';" in text
    assert text.index("name: '/price'") < text.index("  ];")
    assert register_route("price", root) == "exists"


def test_register_route_ignores_dart_named_directories(tmp_path):
    from fship.operations.clean_arch import register_route

    root = _project(tmp_path)
    (root / "lib/domain/models/app_config.dart").mkdir(parents=True)
    (root / "lib/gen.g.dart").write_text("GetPage(")
    routes = root / "lib/app/routes/app_pages.dart"
    routes.parent.mkdir(parents=True)
    routes.write_text(ROUTES)
    assert register_route("price", root) == "added"


PAGES = """import 'package:get/get.dart';

part 'app_routes.dart';

class AppPages {
  static final routes = [
    GetPage(
      name: _Paths.HOME,
      page: () => const HomeView(),
    ),
  ];
}
"""

APP_ROUTES = """part of 'app_pages.dart';

abstract class Routes {
  Routes._();
  static const HOME = _Paths.HOME;
}

abstract class _Paths {
  _Paths._();
  static const HOME = '/home';
}
"""


def test_register_route_uses_routes_and_paths_constants(tmp_path):
    from fship.operations.clean_arch import register_route

    root = _project(tmp_path)
    routes = root / "lib/app/routes"
    routes.mkdir(parents=True)
    (routes / "app_pages.dart").write_text(PAGES)
    (routes / "app_routes.dart").write_text(APP_ROUTES)

    assert register_route("price_list", root) == "added"
    consts = (routes / "app_routes.dart").read_text()
    assert "static const PRICE_LIST = _Paths.PRICE_LIST;" in consts
    assert "static const PRICE_LIST = '/price-list';" in consts
    assert consts.index("PRICE_LIST = _Paths") < consts.index("abstract class _Paths")
    assert "name: _Paths.PRICE_LIST," in (routes / "app_pages.dart").read_text()
    assert register_route("price_list", root) == "exists"
    assert consts.count("static const PRICE_LIST") == 2


def test_form_enum_keys_and_controls(tmp_path):
    from fship.operations.forms import create_form

    root = _project(tmp_path)
    written = create_form("login", ["email:email", "first_name", "remember:bool"], root=root, add_dependency=False)
    folder = root / "lib/core/forms/login"
    assert written == [folder / "login_form.dart", folder / "login_form_controller.dart"]
    ctrl = written[1].read_text()
    assert "enum LoginFormKey {\n  email,\n  firstName,\n  remember,\n}" in ctrl
    assert "LoginFormKey.email.name: FormControl<String>(validators: [Validators.required, Validators.email])" in ctrl
    assert "LoginFormKey.remember.name: FormControl<bool>(value: false)" in ctrl
    view = written[0].read_text()
    assert "formControlName: LoginFormKey.firstName.name" in view
    assert "ReactiveCheckboxListTile" in view
    assert "GetBuilder<LoginFormController>" in view

    scoped = create_form("login", ["email"], "auth", root=root, add_dependency=False)
    assert scoped[0] == root / "lib/features/auth/presentation/forms/login/login_form.dart"


def test_form_rejects_bad_fields(tmp_path):
    from fship.operations.forms import create_form

    root = _project(tmp_path)
    with pytest.raises(ValidationError):
        create_form("login", ["email:nope"], root=root, add_dependency=False)
    with pytest.raises(ValidationError):
        create_form("login", [], root=root, add_dependency=False)
    with pytest.raises(ValidationError):
        create_form("login", ["a", "a"], root=root, add_dependency=False)
