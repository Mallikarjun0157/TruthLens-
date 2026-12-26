import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import models.user_model as user_model_mod
from models.user_model import UserModel


class PasswordResetTests(unittest.TestCase):
    def test_create_and_reset_password_local_store(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_users = Path(tmpdir) / "local_users.json"
            with patch.object(user_model_mod, "LOCAL_USERS_FILE", tmp_users):
                user, err = UserModel.create_user(None, "Test User", "test@example.com", "OldPass123!")
                self.assertIsNone(err)
                self.assertIsNotNone(user)

                token = UserModel.create_password_reset_token(None, "test@example.com")
                self.assertIsNotNone(token)

                # Wrong token fails
                ok, err_msg = UserModel.reset_password_with_token(None, "test@example.com", "wrong-token", "NewPass123!")
                self.assertFalse(ok)
                self.assertIsNotNone(err_msg)

                # Valid token succeeds and clears token
                ok, err_msg = UserModel.reset_password_with_token(None, "test@example.com", token, "NewPass123!")
                self.assertTrue(ok)
                self.assertIsNone(err_msg)

                # Old password no longer works; new password works
                u_old, _ = UserModel.verify_credentials(None, "test@example.com", "OldPass123!")
                u_new, _ = UserModel.verify_credentials(None, "test@example.com", "NewPass123!")
                self.assertIsNone(u_old)
                self.assertIsNotNone(u_new)

                # Reusing token fails
                ok_reuse, _ = UserModel.reset_password_with_token(None, "test@example.com", token, "AnotherPass123!")
                self.assertFalse(ok_reuse)


if __name__ == "__main__":
    unittest.main()
