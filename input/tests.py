import os
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import json
from bs4 import BeautifulSoup

from unittest.mock import patch, MagicMock

# RecipeHistory tests
from .models import RecipeHistory
from .services.history_service import save_to_history
from .services.recipe_processor import RecipeExtractionError
from .services.schemas import Recipe
from .services.html_reducer import find_recipe_jsonld, strip_to_text, reduce
from .services.llm_extractor import *

class RegisterUserTestCase(TestCase):
    def setUp(self):
        self.client = Client()

    def test_successful_registration_with_email(self):
        """New user can be registered plus provide email"""
        response_with_email = self.client.post(
            "/api/register/",
            data=json.dumps(
                {
                    "username": "testuser1",
                    "email": "testemail@mail.com",
                    "password": "testpass123",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(response_with_email.status_code, 201)
        self.assertTrue(User.objects.filter(username="testuser1").exists())

    def test_successful_registration_no_email(self):
        """New user can be registered without providing an email"""
        response_no_email = self.client.post(
            "/api/register/",
            data=json.dumps({"username": "testuser2", "password": "testpass123"}),
            content_type="application/json",
        )
        self.assertEqual(response_no_email.status_code, 201)
        self.assertTrue(User.objects.filter(username="testuser2").exists())

    def test_duplicate_username_rejected(self):
        """Registration is rejected if the username already exists"""
        # Create first user
        self.client.post(
            "/api/register/",
            data=json.dumps({"username": "testuser", "password": "pass123"}),
            content_type="application/json",
        )

        # Try to create same username again
        response = self.client.post(
            "/api/register/",
            data=json.dumps({"username": "testuser", "password": "pass123"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Username already exists", response.json()["error"])

    def test_duplicate_email_rejected(self):
        """Registration is rejected if the email is already in use"""
        # Create first user
        self.client.post(
            "/api/register/",
            data=json.dumps(
                {
                    "username": "testuser",
                    "email": "testemail@mail.com",
                    "password": "pass123",
                }
            ),
            content_type="application/json",
        )

        # Try to create same email again
        response = self.client.post(
            "/api/register/",
            data=json.dumps(
                {
                    "username": "testuser1",
                    "email": "testemail@mail.com",
                    "password": "pass123",
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Email already exists", response.json()["error"])

    def test_missing_username(self):
        """Registration is rejected if the username is missing"""
        response = self.client.post(
            "/api/register/",
            data=json.dumps({"password": "pass123"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Username required", response.json()["error"])

    def test_missing_password(self):
        """Registration is rejected if the password is missing"""
        response = self.client.post(
            "/api/register/",
            data=json.dumps({"username": "testuser"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Password required", response.json()["error"])


class LoginUserTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.test_password = (
            "testpass"  # make accessible for later, since django hashes passwords
        )
        self.test_user = User.objects.create_user(
            username="testuser", password=self.test_password
        )

    def test_successful_login(self):
        """test that user can login successfully"""

        response = self.client.post(
            "/api/login/",
            data=json.dumps(
                {"username": self.test_user.username, "password": self.test_password}
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Authentication successful", response.json()["message"])
        self.assertEqual(response.json()["user_id"], self.test_user.id)

    def test_login_missing_username(self):
        """Test case when username is not provided"""

        response = self.client.post(
            "/api/login/",
            data=json.dumps(
                {
                    # no username
                    "password": self.test_password
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Username required", response.json()["error"])

    def test_login_missing_password(self):
        """Test case where password is not provided"""
        response = self.client.post(
            "/api/login/",
            data=json.dumps(
                {
                    "username": self.test_user.username
                    # no password
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Password required", response.json()["error"])

    def test_login_wrong_username(self):
        """Test wrong credentials - username"""

        response = self.client.post(
            "/api/login/",
            data=json.dumps(
                {
                    "username": "newusername",  # different username
                    "password": self.test_password,
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 401)
        self.assertIn("Invalid username or password.", response.json()["error"])

    def test_login_wrong_password(self):
        """Test wrong credentials - password"""

        response = self.client.post(
            "/api/login/",
            data=json.dumps(
                {
                    "username": self.test_user.username,
                    "password": "wrongpass",  # different password
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 401)
        self.assertIn("Invalid username or password.", response.json()["error"])

    def test_logout(self):
        self.client.login(username=self.test_user, password=self.test_password)

        response = self.client.post(
            "/api/logout/", data=json.dumps({}), content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Logout successful", response.json()["message"])

    def test_logout_not_authenticated(self):
        response = self.client.post(
            "/api/logout/", data=json.dumps({}), content_type="application/json"
        )

        self.assertEqual(response.status_code, 403)


class RecipeHistoryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="pass")

    def test_save_to_history_creates_recipe(self):
        url = "https://www.allrecipes.com/recipe/20680/easy-mexican-casserole/"
        recipe_data = {
            "title": "Test",
            "ingredients": ["egg", "water"],
            "instructions": "Mix",
        }

        _, created = save_to_history(self.user, url=url, recipe_data=recipe_data)

        # Check it was created
        self.assertTrue(created)

        # Check the recipe exists in the database
        self.assertEqual(RecipeHistory.objects.filter(user=self.user).count(), 1)

        # Check the saved title
        saved_recipe = RecipeHistory.objects.get(user=self.user)
        self.assertEqual(saved_recipe.title, recipe_data["title"])

    def test_save_to_history_not_unique(self):
        url = "https://www.allrecipes.com/recipe/20680/easy-mexican-casserole/"

        recipe_data_1 = {
            "title": "Test",
            "ingredients": ["egg", "water"],
            "instructions": "Mix",
        }
        recipe_data_2 = {
            "title": "Test 1",
            "ingredients": ["egg", "water", "sugar"],
            "instructions": "Mix well",
        }

        # First save
        recipe, created = save_to_history(self.user, url=url, recipe_data=recipe_data_1)
        self.assertTrue(created)

        # Check database state
        self.assertEqual(RecipeHistory.objects.filter(user=self.user).count(), 1)
        saved_recipe = RecipeHistory.objects.get(user=self.user)
        self.assertEqual(saved_recipe.title, recipe_data_1["title"])

        # Save again with same URL but new data
        recipe_updated, created_updated = save_to_history(
            self.user, url=url, recipe_data=recipe_data_2
        )
        self.assertFalse(created_updated)

        # Database should still have one record
        self.assertEqual(RecipeHistory.objects.filter(user=self.user).count(), 1)

        # Check that the recipe data was updated
        updated_recipe = RecipeHistory.objects.get(user=self.user)
        self.assertEqual(updated_recipe.title, recipe_data_2["title"])
        self.assertEqual(updated_recipe.ingredients, recipe_data_2["ingredients"])
        self.assertEqual(updated_recipe.instructions, recipe_data_2["instructions"])

        # Check that the timestamp was updated
        self.assertTrue(saved_recipe.date_time < updated_recipe.date_time)

    def test_save_to_history_limits_to_20(self):
        # Add 21 recipes
        for i in range(21):
            save_to_history(
                self.user, url=f"http://example.com/{i}", recipe_data={"title": str(i)}
            )
        self.assertEqual(RecipeHistory.objects.filter(user=self.user).count(), 20)


class CurrentUserTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.test_password = (
            "testpass"  # make accessible for later, since django hashes passwords
        )
        self.test_user = User.objects.create_user(
            username="testuser", password=self.test_password
        )

    def test_authenticated(self):
        """Logged-in user gets their own id and username"""
        self.client.login(username=self.test_user.username, password=self.test_password)
        response = self.client.get("/api/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["user_id"], self.test_user.id)
        self.assertEqual(response.json()["username"], self.test_user.username)

    def test_not_authenticated(self):
        """No Logged-in user gets 401 error"""
        # not logging in
        response = self.client.get("/api/me/")
        self.assertEqual(response.status_code, 401)


class UpdateRecipeTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.test_password = "testpass"
        self.user = User.objects.create_user(
            username="testuser", password=self.test_password
        )
        self.other_user = User.objects.create_user(
            username="otheruser", password=self.test_password
        )
        self.recipe = RecipeHistory.objects.create(
            user=self.user,
            url="http://example.com/recipe",
            title="Original",
            ingredients=["egg"],
            instructions="Mix",
        )

    def test_update_recipe(self):
        # Backdate so the bumped date_time is unambiguously later.
        self.recipe.date_time = timezone.now() - timedelta(days=1)
        self.recipe.save()
        original_date_time = self.recipe.date_time

        self.client.login(username=self.user.username, password=self.test_password)
        payload = {
            "title": "Updated",
            "ingredients": ["egg", "flour"],
            "instructions": "Mix well",
        }
        response = self.client.put(
            f"/api/update/{self.recipe.id}",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["recipe"]["title"], "Updated")

        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.title, "Updated")
        self.assertEqual(self.recipe.ingredients, ["egg", "flour"])
        self.assertEqual(self.recipe.instructions, "Mix well")
        # An edit should resurface the recipe at the top of history, same as
        # re-submitting its URL does in save_to_history.
        self.assertGreater(self.recipe.date_time, original_date_time)

    def test_update_recipe_title_too_long(self):
        self.client.login(username=self.user.username, password=self.test_password)
        payload = {
            "title": "x" * 256,
            "ingredients": [],
            "instructions": "Mix",
        }
        response = self.client.put(
            f"/api/update/{self.recipe.id}",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_update_recipe_null_instructions(self):
        """instructions is nullable on the model, so null must be accepted."""
        self.client.login(username=self.user.username, password=self.test_password)
        payload = {"title": "Updated", "ingredients": ["egg"], "instructions": None}
        response = self.client.put(
            f"/api/update/{self.recipe.id}",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)

        self.recipe.refresh_from_db()
        self.assertIsNone(self.recipe.instructions)

    def test_update_recipe_not_authenticated(self):
        payload = {"title": "Updated", "ingredients": [], "instructions": "Mix"}
        response = self.client.put(
            f"/api/update/{self.recipe.id}",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_update_recipe_wrong_owner(self):
        """A recipe id owned by someone else 404s rather than updating it."""
        self.client.login(
            username=self.other_user.username, password=self.test_password
        )
        payload = {"title": "Hijacked", "ingredients": [], "instructions": "Mix"}
        response = self.client.put(
            f"/api/update/{self.recipe.id}",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.title, "Original")

    def test_update_recipe_missing_title(self):
        self.client.login(username=self.user.username, password=self.test_password)
        payload = {"title": "", "ingredients": [], "instructions": "Mix"}
        response = self.client.put(
            f"/api/update/{self.recipe.id}",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_update_recipe_invalid_ingredients(self):
        self.client.login(username=self.user.username, password=self.test_password)
        payload = {
            "title": "Updated",
            "ingredients": "not a list",
            "instructions": "Mix",
        }
        response = self.client.put(
            f"/api/update/{self.recipe.id}",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)


class GetUrlExtractionFailureTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="pass"
        )

    @patch("input.views.scrape_recipe")
    def test_unsupported_site_returns_422(self, mock_scrape):
        mock_scrape.side_effect = RecipeExtractionError("nope")

        self.client.login(username=self.user.username, password="pass")
        
        response = self.client.post(
                    "/api/",
                    data=json.dumps({"url": "http://example.com/recipe"}),
                    content_type="application/json",
                )

        self.assertEqual(response.status_code, 422)
        # Check the recipe doens't exist in the database
        self.assertEqual(RecipeHistory.objects.filter(user=self.user).count(), 0)

class RecipeSchemaTests(TestCase):
    def test_fields_are_set_correctly(self):
        recipe = Recipe(title='x', ingredients=['a','b'], instructions='y')

        self.assertEqual(recipe.title,'x')
        self.assertIsInstance(recipe.ingredients, list)
        self.assertEqual(recipe.ingredients, ['a','b'])
        self.assertEqual(recipe.instructions, 'y')

class HtmlReducerTests(TestCase):
    def test_find_recipe_jsonld_graph_wrapped_object(self):
        html = """
        <html><head>
            <script type="application/ld+json">
                {
                    "@graph": [
                        { "@type": "Recipe", "name": "Test Recipe" }
                    ]
                }
            </script>
        </head></html>
        """
        soup = BeautifulSoup(html, "html.parser")
        recipe = find_recipe_jsonld(soup)

        self.assertIsNotNone(recipe)
        self.assertEqual(recipe["name"], "Test Recipe")
    
    def test_find_recipe_jsonld_standalone_object(self):
        html = """
        <html><head>
            <script type="application/ld+json">
                {"@type": "Recipe", "name": "Test Recipe"}
            </script>
        </head></html>
        """
        soup = BeautifulSoup(html, "html.parser")
        recipe = find_recipe_jsonld(soup)

        self.assertIsNotNone(recipe)
        self.assertEqual(recipe["name"], "Test Recipe")

    def test_find_recipe_jsonld_no_recipe_type_present(self):
        html = """
        <html><head>
            <script type="application/ld+json">
                {"@type": "Article"}
            </script>
        </head></html>
        """
        soup = BeautifulSoup(html, "html.parser")
        recipe = find_recipe_jsonld(soup)

        self.assertIsNone(recipe)

    def test_find_recipe_jsonld_wrong_script_type(self):
        html = """
        <html><head>
            <script>
                {"@type": "Recipe", "name": "Test Recipe"}
            </script>
        </head></html>
        """
        soup = BeautifulSoup(html, "html.parser")
        recipe = find_recipe_jsonld(soup)

        self.assertIsNone(recipe)

    def test_strip_to_text_removes_script_and_style(self):
        html = """
        <html>
        <head>
            <style>
                body { color: red; }
            </style>
        </head>
        <body>
            <script>
                console.log("this should not appear");
            </script>
            <p>This is the real recipe text.</p>
        </body>
        </html>
        """
        soup = BeautifulSoup(html, "html.parser")
        result = strip_to_text(soup)

        self.assertIn("This is the real recipe text.", result)
        self.assertNotIn("console.log", result)
        self.assertNotIn("color: red", result)

    def test_reduce_returns_jsonld_when_present(self):
        html = """
        <html><head>
            <script type="application/ld+json">
                {"@type": "Recipe", "name": "Test Recipe"}
            </script>
        </head></html>
        """
        result = reduce(html)

        self.assertIn("Test Recipe", result)

    def test_reduce_falls_back_to_stripped_text_when_absent(self):
        html = """
        <html>
        <body>
            <script>
                console.log("this should not appear");
            </script>
            <p>Test Recipe</p>
        </body>
        </html>
        """

        result = reduce(html)

        self.assertIn("Test Recipe", result)
        self.assertNotIn("console.log", result)


class GeminiExtractorTests(TestCase):
    @patch("input.services.llm_extractor.genai.Client") # use MagicMock, not really calling Gemini
    def test_gemini_extract_returns_recipe(self, mock_client_cls):
        fake_recipe = Recipe(title="T", ingredients=["a"], instructions="do it")
        mock_response = MagicMock(parsed=fake_recipe)

        mock_client = mock_client_cls.return_value.__enter__.return_value
        mock_client.models.generate_content.return_value = mock_response

        result = gemini_extract(text="page text", prompt="p", api_key="fake-key", model="fake-model")

        self.assertEqual(result, fake_recipe)

    @patch("input.services.llm_extractor.genai.Client")
    def test_gemini_extract_raises_on_none_parsed(self, mock_client_cls):
        mock_response = MagicMock(parsed=None)
        mock_client = mock_client_cls.return_value.__enter__.return_value
        mock_client.models.generate_content.return_value = mock_response

        with self.assertRaises(ExtractionError):
            # Gemini "succeeded" but gave nothing parseable → code raises ExtractionError
            gemini_extract(text="t", prompt="p", api_key="k", model="m")

    @patch("input.services.llm_extractor.genai.Client")
    def test_gemini_extract_wraps_sdk_exception(self, mock_client_cls):
        mock_client = mock_client_cls.return_value.__enter__.return_value
        mock_client.models.generate_content.side_effect = RuntimeError("network down")

        with self.assertRaises(ExtractionError):
            # Checks: raw SDK exception gets caught and re-raised as ExtractionError, 
            # not leaked up as-is.
            gemini_extract(text="t", prompt="p", api_key="k", model="m")


class GetExtractorTests(TestCase):
    def test_fake_provider_returns_fake_extract(self):
        with patch.dict(os.environ, {"LLM_PROVIDER": "fake"}):
            self.assertIs(get_extractor(), fake_extract)

    def test_unknown_provider_raises(self):
        with patch.dict(os.environ, {"LLM_PROVIDER": "nonsense"}):
            with self.assertRaises(ValueError):
                get_extractor()

    def test_gemini_provider_without_key_raises(self):
        with patch.dict(os.environ, {"LLM_PROVIDER": "gemini", "GEMINI_API_KEY": ""}):
            with self.assertRaises(ValueError):
                get_extractor()

    @patch("input.services.llm_extractor.genai.Client")
    def test_gemini_provider_with_key_returns_bound_extractor(self, mock_client_cls):
        fake_recipe = Recipe(title="T", ingredients=["a"], instructions="do it")
        mock_client = mock_client_cls.return_value.__enter__.return_value
        mock_client.models.generate_content.return_value = MagicMock(parsed=fake_recipe)

        with patch.dict(os.environ, {"LLM_PROVIDER": "gemini", "GEMINI_API_KEY": "real-key"}):
            extractor = get_extractor()
            result = extractor(text="page text")

        self.assertEqual(result, fake_recipe)