import unittest

import maxlib.entities


class EntityWrappersTest(unittest.TestCase):
    def test_user_wrapper_reads_common_profile_fields(self) -> None:
        user = maxlib.entities.User(
            {
                "userId": "u1",
                "firstName": "Ada",
                "lastName": "Lovelace",
                "login": "ada",
                "isBot": True,
            }
        )

        self.assertEqual(user.id, "u1")
        self.assertEqual(user.name, "Ada Lovelace")
        self.assertEqual(user.username, "ada")
        self.assertTrue(user.is_bot)
        self.assertEqual(maxlib.entities.User({"displayName": "Visible"}).name, "Visible")

    def test_chat_wrapper_reads_common_chat_fields(self) -> None:
        chat = maxlib.entities.Chat(
            {
                "chatId": "c1",
                "title": "Test chat",
                "chatType": "CHANNEL",
                "participantsCount": 5,
            }
        )

        self.assertEqual(chat.id, "c1")
        self.assertEqual(chat.title, "Test chat")
        self.assertEqual(chat.type, "CHANNEL")
        self.assertEqual(chat.members_count, 5)
        self.assertTrue(chat.is_channel)

    def test_organization_wrapper_reads_common_fields(self) -> None:
        organization = maxlib.entities.Organization(
            {
                "organizationId": "org1",
                "name": "Org",
                "description": "About",
            }
        )

        self.assertEqual(organization.id, "org1")
        self.assertEqual(organization.title, "Org")
        self.assertEqual(organization.description, "About")

    def test_extractors_read_list_response_shapes(self) -> None:
        users = maxlib.entities.users_from_response(
            {"payload": {"profiles": {"u1": {"id": "u1"}, "u2": {"userId": "u2"}}}}
        )
        chats = maxlib.entities.chats_from_response(
            {"result": {"chats": [{"chatId": "c1"}, {"chatId": "c2"}]}}
        )
        organizations = maxlib.entities.organizations_from_response(
            {"organizations": [{"organizationId": "org1"}]}
        )

        self.assertEqual([user.id for user in users], ["u1", "u2"])
        self.assertEqual([chat.id for chat in chats], ["c1", "c2"])
        self.assertEqual([organization.id for organization in organizations], ["org1"])

    def test_single_extractors_read_common_response_shapes(self) -> None:
        chat = maxlib.entities.chat_from_response({"payload": {"chatId": "chat"}})
        user = maxlib.entities.user_from_response({"profile": {"userId": "user"}})

        self.assertEqual(chat.id, "chat")
        self.assertEqual(user.id, "user")
        self.assertIsNone(maxlib.entities.chat_from_response({"ok": True}))
        self.assertIsNone(maxlib.entities.user_from_response({"ok": True}))


if __name__ == "__main__":
    unittest.main()
