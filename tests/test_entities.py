import unittest

import maxlib.entities


class EntityWrappersTest(unittest.TestCase):
    def test_user_wrapper_reads_common_profile_fields(self) -> None:
        user = maxlib.entities.User(
            {
                "userId": "u1",
                "firstName": "Ada",
                "lastName": "Lovelace",
                "link": "ada_l",
                "description": "Analytical engine notes.",
                "login": "ada",
                "isBot": True,
            }
        )

        self.assertEqual(user.id, "u1")
        self.assertEqual(user.name, "Ada Lovelace")
        self.assertEqual(user.first_name, "Ada")
        self.assertEqual(user.last_name, "Lovelace")
        self.assertEqual(user.username, "ada")
        self.assertEqual(user.link, "ada_l")
        self.assertEqual(user.bio, "Analytical engine notes.")
        self.assertTrue(user.is_bot)
        self.assertEqual(maxlib.entities.User({"displayName": "Visible"}).name, "Visible")
        self.assertEqual(maxlib.entities.User({"username": "visible"}).link, "visible")

    def test_user_wrapper_reads_max_contact_names(self) -> None:
        user = maxlib.entities.User(
            {
                "id": 140442136,
                "names": [
                    {"type": "LOCAL", "firstName": "Local"},
                    {"type": "ONEME", "firstName": "Max", "lastName": "User"},
                ],
            }
        )

        self.assertEqual(user.id, 140442136)
        self.assertEqual(user.name, "Max User")
        self.assertEqual(user.first_name, "Max")
        self.assertEqual(user.last_name, "User")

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

    def test_folder_wrapper_reads_common_fields(self) -> None:
        folder = maxlib.entities.Folder(
            {
                "folderId": "folder1",
                "name": "Important",
                "include": ["chat1", None, {"bad": True}],
                "favorites": ["chat2"],
                "filters": ["unread"],
                "options": ["exclude_muted"],
            }
        )

        self.assertEqual(folder.id, "folder1")
        self.assertEqual(folder.title, "Important")
        self.assertEqual(folder.included_chat_ids, ["chat1"])
        self.assertEqual(folder.favorite_chat_ids, ["chat2"])
        self.assertEqual(folder.filters, ["unread"])
        self.assertEqual(folder.options, ["exclude_muted"])

    def test_extractors_read_list_response_shapes(self) -> None:
        users = maxlib.entities.users_from_response(
            {"payload": {"profiles": {"u1": {"id": "u1"}, "u2": {"userId": "u2"}}}}
        )
        contacts = maxlib.entities.users_from_response(
            {"contacts": [{"id": "contact1"}]}
        )
        chats = maxlib.entities.chats_from_response(
            {"result": {"chats": [{"chatId": "c1"}, {"chatId": "c2"}]}}
        )
        organizations = maxlib.entities.organizations_from_response(
            {"organizations": [{"organizationId": "org1"}]}
        )
        folders = maxlib.entities.folders_from_response(
            {"payload": {"folders": {"f1": {"folderId": "f1"}, "f2": {"id": "f2"}}}}
        )

        self.assertEqual([user.id for user in users], ["u1", "u2"])
        self.assertEqual([contact.id for contact in contacts], ["contact1"])
        self.assertEqual([chat.id for chat in chats], ["c1", "c2"])
        self.assertEqual([organization.id for organization in organizations], ["org1"])
        self.assertEqual([folder.id for folder in folders], ["f1", "f2"])

    def test_single_extractors_read_common_response_shapes(self) -> None:
        chat = maxlib.entities.chat_from_response({"payload": {"chatId": "chat"}})
        user = maxlib.entities.user_from_response({"profile": {"userId": "user"}})

        self.assertEqual(chat.id, "chat")
        self.assertEqual(user.id, "user")
        self.assertIsNone(maxlib.entities.chat_from_response({"ok": True}))
        self.assertIsNone(maxlib.entities.user_from_response({"ok": True}))


if __name__ == "__main__":
    unittest.main()
