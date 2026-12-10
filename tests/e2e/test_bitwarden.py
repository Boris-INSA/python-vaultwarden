import os
import unittest

from vaultwarden.clients.bitwarden import BitwardenAPIClient
from vaultwarden.models.bitwarden import get_organization

# Get Bitwarden credentials from environment variables
url = os.environ.get("BITWARDEN_URL", None)
email = os.environ.get("BITWARDEN_EMAIL", None)
password = os.environ.get("BITWARDEN_PASSWORD", None)
client_id = os.environ.get("BITWARDEN_CLIENT_ID", None)
client_secret = os.environ.get("BITWARDEN_CLIENT_SECRET", None)
device_id = os.environ.get("BITWARDEN_DEVICE_ID", None)

# Get test organization id from environment variables
test_organization = os.environ.get("BITWARDEN_TEST_ORGANIZATION", None)

client_with_mail = BitwardenAPIClient(
    url,
    email,
    password,
    client_id,
    client_secret,
    device_id,
)

client_without_mail = BitwardenAPIClient(
    url,
    None,
    password,
    client_id,
    client_secret,
    device_id,
)


class BitwardenBaseTests:
    def setup_base(self):
        self.organization = get_organization(self.bitwarden, test_organization)
        self.test_colls_names = self.organization.collections(as_dict=True)
        self.test_colls_ids = self.organization.collections()
        self.test_users = self.organization.users()
        self.test_org_ciphers = self.organization.ciphers()
        self.test_collection_1_ciphers = self.organization.ciphers(
            self.test_colls_names.get("test-collection").Id
        )
        self.test_collection_2_ciphers = self.organization.ciphers(
            self.test_colls_names.get("test-collection-2").Id
        )
        self.test_collection_1_users = self.test_colls_names.get(
            "test-collection"
        ).users()
        self.test_collection_2_users = self.test_colls_names.get(
            "test-collection-2"
        ).users()

    def test_get_organization_users(self):
        self.assertEqual(len(self.test_users), 2)

    def test_get_organization_items(self):
        self.assertEqual(len(self.test_org_ciphers), 1)

    def test_get_organization_collection_1_item(self):
        self.assertEqual(len(self.test_collection_1_ciphers), 0)

    def test_get_organization_collection_2_items(self):
        self.assertEqual(len(self.test_collection_2_ciphers), 1)

    def test_get_organizations_collections(self):
        # 2 test collections + default collection
        self.assertEqual(len(self.test_colls_ids), 3)

    def test_get_users_of_collection_1(self):
        # 2 test collections + default collection
        self.assertEqual(len(self.test_collection_1_users), 0)

    def test_get_users_of_collection_2(self):
        self.assertEqual(len(self.test_collection_2_users), 1)

    def test_create_delete_collection(self):
        len_old_colls = len(self.organization.collections(force_refresh=True))
        new_coll = self.organization.create_collection("create_delete_test")
        new_colls = self.organization.collections(force_refresh=True)
        self.assertEqual(len(new_colls), len_old_colls + 1)
        # Create again a collection with the same name
        new_coll2 = self.organization.create_collection("create_delete_test")
        self.assertIsNone(new_coll2)
        self.assertEqual(len(new_colls), len_old_colls + 1)
        # Delete collection
        self.organization.delete_collection(new_coll.Id)
        new_colls = self.organization.collections(force_refresh=True)
        self.assertEqual(len(new_colls), len_old_colls)
        # Try to delete again the deleted collection
        self.organization.delete_collection(new_coll.Id)
        new_colls = self.organization.collections(force_refresh=True)
        self.assertEqual(len(new_colls), len_old_colls)

    def test_set_users_of_collection(self):
        coll = self.test_colls_names.get("test-collection")
        coll.set_users(self.test_collection_2_users)
        users = coll.users()
        self.assertEqual(len(users), 1)
        coll.set_users(self.test_collection_1_users)
        users = coll.users()
        self.assertEqual(len(users), 0)

    def test_add_remove_collection_from_user(self):
        user_org_id = self.test_collection_2_users[0].UserId
        user_infos = self.organization.user(user_org_id)
        collection_2 = self.test_colls_names.get("test-collection-2")
        user_infos.remove_collections([collection_2.Id])
        self.assertEqual(
            len(collection_2.users()),
            0,
        )
        user_infos.add_collections([collection_2.Id])
        users = collection_2.users()
        self.assertEqual(
            len(users),
            1,
        )

    def test_invite_user_than_remove(self):
        resp = self.organization.invite("test-user-3@example.com")
        self.assertTrue(resp.is_success)
        user = self.organization.user_search(
            "test-user-3@example.com", force_refresh=True
        )
        self.assertIsNotNone(user)
        user.delete()

    def test_rename_organization(self):
        old_name = self.organization.Name
        new_name = "new_test_organization"
        self.organization.rename(new_name)
        self.assertEqual(self.organization.Name, new_name)
        self.organization.rename(old_name)
        self.assertEqual(self.organization.Name, old_name)

    def test_add_remove_collection_cipher(self):
        cipher = self.test_org_ciphers[0]
        old_colls = cipher.CollectionIds
        collection_1 = self.test_colls_ids[0]
        cipher.add_collections(collections=[collection_1.Id])
        res = self.organization.ciphers(force_refresh=True)
        self.assertEqual(len(res), 1)
        self.assertEqual(len(res[0].CollectionIds), 2)
        cipher.update_collection(old_colls)

    def test_add_groups_then_remove(self):
        groups = self.organization.groups()
        self.assertEqual(len(groups), 0)

        # add_group
        self.organization.add_group("Test Group 1")
        groups = self.organization.groups()  # Don't refresh cache
        self.assertEqual(len(groups), 1)

        self.organization.add_group("Test Group 1")
        groups = self.organization.groups(force_refresh=True)
        self.assertEqual(len(groups), 1)

        self.organization.add_group("Test Group 2")
        groups = self.organization.groups(force_refresh=True, as_dict=True)
        self.assertEqual(len(groups), 2)

        # rename_group
        self.assertRaisesRegex(
            ValueError,
            "Unable to rename group 'Test Group 1' to 'Test Group 2' as a"
            " group 'Test Group 2' already exist",
            self.organization.rename_group,
            "Test Group 1",
            "Test Group 2",
        )

        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'Unknown Group' doesn't exist$",
            self.organization.rename_group,
            "Unknown Group",
            "Test Group 1 renamed",
        )

        self.organization.rename_group("Test Group 1", "Test Group 1 renamed")

        # delete_group
        self.organization.delete_group("Test Group 2")
        groups = self.organization.groups()  # Don't refresh cache
        self.assertEqual(len(groups), 1)

        self.organization.delete_group("Test Group 2")
        groups = self.organization.groups()  # Don't refresh cache
        self.assertEqual(len(groups), 1)

        self.organization.delete_group("Test Group 1 renamed")
        groups = self.organization.groups(force_refresh=True)
        self.assertEqual(len(groups), 0)

    def test_add_group_with_members_then_remove(self):
        groups = self.organization.groups()
        self.assertEqual(len(groups), 0)

        self.organization.add_group("Test Group 1")
        groups = self.organization.groups()
        group = self.organization.group("Test Group 1")
        self.assertEqual(len(groups), 1)

        members = self.organization.get_group_members(group.Name)
        self.assertEqual(len(members), 0)

        group = self.organization.group("Test Group 1")
        users = [
            self.organization.user_search("test-account@example.com").Id,
            "test-account-2@example.com",
        ]

        self.assertRaisesRegex(
            ValueError,
            "^Those specified members were not found : ",
            self.organization.add_group_members,
            group.Id,
            ["test-account@example.com", "unknown-account@example.com"],
        )
        self.assertEqual(len(members), 0)

        self.organization.add_group_members(group.Id, users)
        members = self.organization.get_group_members(group.Id)
        self.assertEqual(len(members), 2)

        self.organization.remove_all_group_members(group.Name)
        members = self.organization.get_group_members(group.Id)
        self.assertEqual(len(members), 0)

        self.organization.add_group_members(group.Id, users)
        members = self.organization.get_group_members(group.Id)
        self.assertEqual(len(members), 2)

        self.organization.set_group_members(group.Name, [users[0]])
        members = self.organization.get_group_members(group.Id)
        self.assertEqual(len(members), 1)

        self.organization.add_group_members(group.Name, users)
        members = self.organization.get_group_members(group.Id)
        self.assertEqual(len(members), 2)

        self.organization.remove_group_members(group.Name, [users[0]])
        members = self.organization.get_group_members(group.Id)
        self.assertEqual(len(members), 1)

        self.organization.rename_group("Test Group 1", "Test Group 1 renamed")
        members = self.organization.get_group_members("Test Group 1 renamed")
        self.assertEqual(len(members), 1)

        self.organization.delete_group("Test Group 1 renamed")
        groups = self.organization.groups(force_refresh=True)
        self.assertEqual(len(groups), 0)

    def test_update_members_of_unknown_group(self):
        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'Unknown Group' doesn't exist$",
            self.organization.get_group_members,
            "Unknown Group",
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'Unknown Group' doesn't exist$",
            self.organization.add_group_members,
            "Unknown Group",
            ["test-account@example.com", "unknown-account@example.com"],
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'Unknown Group' doesn't exist$",
            self.organization.set_group_members,
            "Unknown Group",
            ["test-account@example.com", "unknown-account@example.com"],
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'Unknown Group' doesn't exist$",
            self.organization.remove_group_members,
            "Unknown Group",
            ["test-account@example.com", "unknown-account@example.com"],
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'Unknown Group' doesn't exist$",
            self.organization.remove_all_group_members,
            "Unknown Group",
        )

    def test_rename_collection(self):
        # ['Default collection', 'test-collection', 'test-collection-2']
        coll2 = self.organization.collection("test-collection-2")
        self.assertIsNotNone(coll2)
        coll3 = self.organization.collection("test-collection-3")
        self.assertIsNone(coll3)

        self.assertRaisesRegex(
            ValueError,
            "^Unable to rename collection 'test-collection-2' to"
            " 'test-collection' as a collection 'test-collection'"
            " already exist$",
            self.organization.rename_collection,
            "test-collection-2",
            "test-collection",
        )

        self.assertRaisesRegex(
            ValueError,
            "^Unable to rename collection 'test-collection-9' to"
            " 'test-collection-3' as a collection 'test-collection-9'"
            " doesn't exist$",
            self.organization.rename_collection,
            "test-collection-9",
            "test-collection-3",
        )

        self.organization.rename_collection(
            "test-collection-2",
            "test-collection-3"
        )

        coll2 = self.organization.collection("test-collection-2")
        self.assertIsNone(coll2)
        coll3 = self.organization.collection("test-collection-3")
        self.assertIsNotNone(coll3)

        self.organization.rename_collection(
            "test-collection-3",
            "test-collection-2"
        )

    def test_collection_acl(self):
        self.organization.add_group("Group1")
        self.organization.add_group("Group2")
        coll = self.organization.collection("test-collection")
        self.assertEqual(len(coll.Users), 1)  # Owner is already present
        self.assertEqual(len(coll.Groups), 0)

        # add_collection_group_acl
        self.organization.add_collection_group_acl(
            "test-collection",
            groupname="Group1",
            readonly=False,
            hidepasswords=False,
            manage=True,
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified collection 'unknown-collection' doesn't exist$",
            self.organization.add_collection_group_acl,
            "unknown-collection",
            groupname="Group1",
            readonly=False,
            hidepasswords=False,
            manage=True,
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'unknown-group' doesn't exist$",
            self.organization.add_collection_group_acl,
            "test-collection",
            groupname="unknown-group",
            readonly=False,
            hidepasswords=False,
            manage=True,
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'Group1' already exist in"
            " collection 'test-collection' rights$",
            self.organization.add_collection_group_acl,
            "test-collection",
            groupname="Group1",
            readonly=False,
            hidepasswords=False,
            manage=True,
        )

        # add_collection_user_acl
        self.organization.add_collection_user_acl(
            "test-collection",
            username="test-account-2@example.com",
            readonly=True,
            hidepasswords=True,
            manage=False,
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified collection 'unknown-collection' doesn't exist$",
            self.organization.add_collection_user_acl,
            "unknown-collection",
            username="test-account-2@example.com",
            readonly=True,
            hidepasswords=True,
            manage=False,
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified user 'unknown@example.com' doesn't exist$",
            self.organization.add_collection_user_acl,
            "test-collection",
            username="unknown@example.com",
            readonly=True,
            hidepasswords=True,
            manage=False,
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified user 'test-account-2@example.com' already exist in"
            " collection 'test-collection' rights$",
            self.organization.add_collection_user_acl,
            "test-collection",
            username="test-account-2@example.com",
            readonly=True,
            hidepasswords=True,
            manage=False,
        )

        # modify_collection_group_acl
        self.organization.modify_collection_group_acl(
            "test-collection",
            groupname="Group1",
            readonly=True,
            hidepasswords=True,
            manage=False,
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified collection 'unknown-collection' doesn't exist$",
            self.organization.modify_collection_group_acl,
            "unknown-collection",
            groupname="Group1",
            readonly=True,
            hidepasswords=True,
            manage=False,
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'unknown-group' doesn't exist$",
            self.organization.modify_collection_group_acl,
            "test-collection",
            groupname="unknown-group",
            readonly=True,
            hidepasswords=True,
            manage=False,
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'Group2' doesn't exist in"
            " collection 'test-collection' rights$",
            self.organization.modify_collection_group_acl,
            "test-collection",
            groupname="Group2",
            readonly=True,
            hidepasswords=True,
            manage=False,
        )

        # modify_collection_user_acl
        self.organization.modify_collection_user_acl(
            "test-collection",
            username="test-account-2@example.com",
            readonly=False,
            hidepasswords=False,
            manage=True,
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified collection 'unknown-collection' doesn't exist$",
            self.organization.modify_collection_user_acl,
            "unknown-collection",
            username="test-account-2@example.com",
            readonly=False,
            hidepasswords=False,
            manage=True,
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified user 'unknown@example.com' doesn't exist$",
            self.organization.modify_collection_user_acl,
            "test-collection",
            username="unknown@example.com",
            readonly=False,
            hidepasswords=False,
            manage=True,
        )

        coll = self.organization.collection("test-collection")
        self.assertEqual(len(coll.Users), 2)
        self.assertEqual(len(coll.Groups), 1)

        # remove_collection_group_acl
        self.organization.remove_collection_group_acl(
            "test-collection",
            groupname="Group1",
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified collection 'unknown-collection' doesn't exist$",
            self.organization.remove_collection_group_acl,
            "unknown-collection",
            groupname="Group1",
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'unknown-group' doesn't exist$",
            self.organization.remove_collection_group_acl,
            "test-collection",
            groupname="unknown-group",
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified group 'Group2' doesn't exist in"
            " collection 'test-collection' rights$",
            self.organization.remove_collection_group_acl,
            "test-collection",
            groupname="Group2",
        )

        # remove_collection_user_acl
        self.organization.remove_collection_user_acl(
            collectionname="test-collection",
            username="test-account-2@example.com"
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified collection 'unknown-collection' doesn't exist$",
            self.organization.remove_collection_user_acl,
            "unknown-collection",
            username="test-account-2@example.com",
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified user 'unknown@example.com' doesn't exist$",
            self.organization.remove_collection_user_acl,
            "test-collection",
            username="unknown@example.com",
        )
        self.assertRaisesRegex(
            ValueError,
            "^Specified user 'test-account-2@example.com' doesn't exist in"
            " collection 'test-collection' rights$",
            self.organization.remove_collection_user_acl,
            "test-collection",
            username="test-account-2@example.com",
        )

        self.organization.delete_group("Group1")
        self.organization.delete_group("Group2")

    def test_deduplicate(self):
        # Todo build test fixtures and delete them at the end of the test
        return


class BitwardenWithEmailTests(unittest.TestCase, BitwardenBaseTests):
    def setUp(self):
        self.bitwarden = client_with_mail
        self.setup_base()


class BitwardenWithoutEmailTests(unittest.TestCase, BitwardenBaseTests):
    def setUp(self):
        self.bitwarden = client_without_mail
        self.setup_base()


if __name__ == "__main__":
    unittest.main()
