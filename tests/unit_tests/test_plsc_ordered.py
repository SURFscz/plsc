from unittest import TestCase
from unittest.mock import Mock

import plsc_ordered


class TestPlscOrdered(TestCase):

    def test_create_skips_users_without_username(self):
        # Arrange
        service = "test-service"
        basedn = "dc=example,dc=org"
        co_identifier = "example.test-co"
        co_dn = f"o={co_identifier},dc=ordered,dc={service},{basedn}"
        people_dn = f"ou=People,{co_dn}"
        all_group_dn = f"cn=@all,ou=Groups,{co_dn}"

        valid_user = {
            "uid": "alice",
            "username": "alice",
            "status": "active",
        }
        missing_username_user = {
            "uid": "missing-username",
            "username": None,
            "status": "active",
        }

        src = Mock()
        src.service_collaborations.return_value = {
            service: {
                "cos": {
                    "co-id": {
                        "short_name": "test-co",
                        "organisation": {"short_name": "example"},
                        "identifier": "co-id",
                        "admins": [],
                    }
                },
                "service_id": 1,
                "enabled": True,
                "abbreviation": "Test",
                "name": "Test service",
                "aup": None,
                "pp": None,
                "ldap_password": None,
            }
        }
        src.groups.return_value = {}
        src.users.return_value = {
            "valid-id": {"user": valid_user, "groups": []},
            "missing-username-id": {
                "user": missing_username_user,
                "groups": [],
            },
        }

        dst = Mock()
        dst.basedn = basedn
        admin_dn = f"cn=admin,dc={service},{basedn}"
        dst.find.side_effect = lambda dn, *args, **kwargs: (
            {admin_dn: {}} if dn == admin_dn else {}
        )
        dst.rfind.return_value = {}

        # Act
        plsc_ordered.create(src, dst)

        # Assert
        stored_entries = dst.store.call_args_list
        stored_people_dns = [
            call.args[0]
            for call in stored_entries
            if call.args[0].startswith(f"uid=,")
            or ",ou=People," in call.args[0]
        ]

        self.assertIn(f"uid=alice,{people_dn}", stored_people_dns)
        self.assertNotIn(f"uid=None,{people_dn}", stored_people_dns)

        all_group_entries = [
            call.args[1]
            for call in stored_entries
            if call.args[0] == all_group_dn
        ]
        self.assertEqual(len(all_group_entries), 1)
        self.assertEqual(
            all_group_entries[0]["member"], [f"uid=alice,{people_dn}"]
        )
