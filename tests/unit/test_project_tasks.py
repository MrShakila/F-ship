"""Unit tests for the Python ports of the helper scripts."""

import pytest

from fship.errors import ValidationError
from fship.operations.api_scaffold import create_api, to_snake_case
from fship.operations.apilog import SEPARATOR, split_api_log
from fship.operations.appname import rename_dart_package, update_flavor_names
from fship.operations.envs import dart_var_name, extract_firebase_env, generate_envs, parse_firebase_options


def test_dart_var_name():
    assert dart_var_name("API_URL") == "api_url"
    assert dart_var_name("DEVTOKENA") == "devTokenA"


def test_generate_envs_requires_example(tmp_path):
    with pytest.raises(ValidationError):
        generate_envs(tmp_path, "app")


def test_generate_envs(tmp_path):
    (tmp_path / ".env.example").write_text("# c\nAPI_URL=x\nTOKEN=y\n")
    written = generate_envs(tmp_path, "my_app")
    assert len(written) == 5
    dev = (tmp_path / "lib/infrastructure/config/env/env.dev/env.dev.dart").read_text()
    assert "part 'env.dev.g.dart';" in dev
    assert "@Envied(name: 'DevEnv', path: '.env.dev', requireEnvFile: true)" in dev
    assert "static String api_url = _DevEnv.api_url;" in dev
    master = (tmp_path / "lib/infrastructure/config/env/env.dart").read_text()
    assert "import 'package:my_app/domain/enums/flavor.dart';" in master
    assert "case Flavor.qa:\n        return QaEnv.token;" in master


OPTIONS = """class DefaultFirebaseOptions {
  static const FirebaseOptions android = FirebaseOptions(
    apiKey: 'k1',
    appId: "a1",
  );
}
"""


def test_extract_firebase_env(tmp_path):
    src = tmp_path / "opts.dart"
    src.write_text(OPTIONS)
    assert parse_firebase_options(OPTIONS) == {"APIKEYANDROID": "k1", "APPIDANDROID": "a1"}
    env = tmp_path / ".env.dev"
    env.write_text('APIKEYANDROID=old\nOTHER=1\n')
    assert extract_firebase_env(src, [env])
    text = env.read_text()
    assert 'APIKEYANDROID="k1"' in text and 'APPIDANDROID="a1"' in text and "OTHER=1" in text
    assert "old" not in text


def test_to_snake_case():
    assert to_snake_case("AppUserModel") == "app_user_model"


def _api_project(tmp_path):
    api = tmp_path / "lib/infrastructure/dal/services/api"
    api.mkdir(parents=True)
    (api / "api_cancel_token_keys.dart").write_text("class Keys {\n}\n")
    (api / "api.dart").write_text("abstract class Api {\n}\n")
    (api / "api_provider.dart").write_text("class P {\n}\n")
    (api / "api_client.dart").write_text("switch (x) {\n        case String:\n}\n")
    return api


def test_create_api(tmp_path):
    api = _api_project(tmp_path)
    done = create_api("getUser", "GET", "/user", "AppUserModel", "shop", tmp_path)
    assert len(done) == 6
    assert "String get getUser => 'getUser';" in (api / "api_cancel_token_keys.dart").read_text()
    assert "Future<AppUserModel> getUser();" in (api / "api.dart").read_text()
    provider = (api / "api_provider.dart").read_text()
    assert "_apiClient.get(\n    '/user'," in provider
    assert "import 'package:shop/domain/models/app_user/app_user_model.dart';" in provider
    assert "case AppUserModel:" in (api / "api_client.dart").read_text()
    model = (tmp_path / "lib/domain/models/app_user/app_user_model.dart").read_text()
    assert "abstract class AppUserModel with _$AppUserModel" in model
    assert "= _AppUserModel;" in model and "_$AppUserModelFromJson" in model
    # idempotent
    assert create_api("getUser", "get", "/user", "AppUserModel", "shop", tmp_path) == []


def test_split_api_log(tmp_path):
    log = tmp_path / "api_log.txt"
    log.write_text(
        f"{SEPARATOR}\nGET\nhttps://h.com/leads/api/v1.0/web/leads/get?id=1\nbody\n"
        f"{SEPARATOR}\nPOST\nhttps://h.com/leads/api/v1.0/web/leads/get\nbody2\n"
    )
    assert split_api_log(log, tmp_path / "apis") == 1
    text = (tmp_path / "apis" / "web_leads_get.txt").read_text()
    assert "body" in text and "body2" in text


def test_rename_dart_package(tmp_path):
    (tmp_path / "pubspec.yaml").write_text("name: old_app\nversion: 1.0.0+1\n")
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "a.dart").write_text("import 'package:old_app/b.dart';\n")
    assert rename_dart_package("new_app", tmp_path) == "old_app"
    assert (tmp_path / "pubspec.yaml").read_text().startswith("name: new_app")
    assert "package:new_app/b.dart" in (tmp_path / "lib" / "a.dart").read_text()
    with pytest.raises(ValidationError):
        rename_dart_package("Bad Name", tmp_path)


def test_update_flavor_names(tmp_path):
    gradle = tmp_path / "android/app"
    gradle.mkdir(parents=True)
    (gradle / "build.gradle").write_text(
        'dev { resValue "string", "app_name", "Old Dev" }\n'
        'prod {\n resValue "string", "app_name", "Old"\n}\n'
    )
    update_flavor_names("Shop", tmp_path)
    text = (gradle / "build.gradle").read_text()
    assert '"Shop Dev"' in text and 'app_name", "Shop"' in text
