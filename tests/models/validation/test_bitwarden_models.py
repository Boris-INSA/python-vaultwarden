import unittest

from pydantic import TypeAdapter
from vaultwarden.models.bitwarden import (
    CollectionUser,
    GroupDetails,
    Organization,
    OrganizationCollection,
    OrganizationUserDetails,
    ResplistBitwarden,
)


class TestBitwardenModels(unittest.TestCase):
    @staticmethod
    def read_json_payload(file_path):
        with open(file_path, "r") as file:
            return file.read()

    def test_organization(self):
        payload = self.read_json_payload(
            "tests/fixtures/test-organization/organization_camel.json"
        )
        data = Organization.model_validate_json(payload)
        assert data.Name == "Test Organization"

    def test_organization_users(self):
        payload = self.read_json_payload(
            "tests/fixtures/test-organization/users_camel.json"
        )
        users = ResplistBitwarden[OrganizationUserDetails].model_validate_json(
            payload,
            context={"parent_id": "cda840d2-1de0-4f31-bd49-b30dacd7e8b0"},
        )
        assert len(users.Data) == 2
        assert users.Data[0].Email == "test-account@example.com"
        assert users.Data[1].Email == "test-account-2@example.com"

    def test_organization_collections(self):
        payload1 = self.read_json_payload(
            "tests/fixtures/test-organization/collections/test-collection/users_camel.json"
        )
        payload2 = self.read_json_payload(
            "tests/fixtures/test-organization/collections/test-collection-2/users_camel.json"
        )
        collection1 = TypeAdapter(list[CollectionUser]).validate_json(
            payload1,
            context={"parent_id": "9ed17918-31f6-4ac5-ac82-c11541cd8a7c"},
        )
        collection2 = TypeAdapter(list[CollectionUser]).validate_json(
            payload2,
            context={"parent_id": "3c73f14f-5a01-4016-98bb-9605146a1a49"},
        )

        assert len(collection1) == 0
        assert len(collection2) == 1

    def test_organization_collection_details(self):
        payload1 = self.read_json_payload(
            "tests/fixtures/test-organization/collections/test-collection/details_camel.json"
        )
        collection1 = OrganizationCollection.model_validate_json(
            payload1,
            context={"parent_id": "cda840d2-1de0-4f31-bd49-b30dacd7e8b0"},
        )
        payload2 = self.read_json_payload(
            "tests/fixtures/test-organization/collections/test-collection-2/details_camel.json"
        )
        collection2 = OrganizationCollection.model_validate_json(
            payload2,
            context={"parent_id": "cda840d2-1de0-4f31-bd49-b30dacd7e8b0"},
        )
        payload3 = self.read_json_payload(
            "tests/fixtures/test-organization/collections/test-collection-3/details_camel.json"
        )
        collection3 = ResplistBitwarden[
            OrganizationCollection
        ].model_validate_json(
            payload3,
            context={"parent_id": "9ed17918-31f6-4ac5-ac82-c11541cd8a7c"},
        )

        assert len(collection1.Groups) == 0
        assert len(collection1.Users) == 0

        assert len(collection2.Groups) == 0
        assert len(collection2.Users) == 1

        assert len(collection3.Data) == 1
        assert len(collection3.Data[0].Groups) == 2
        assert len(collection3.Data[0].Users) == 1

    def test_organization_groups(self):
        payload = self.read_json_payload(
            "tests/fixtures/test-organization/groups_camel.json"
        )
        groups = ResplistBitwarden[GroupDetails].model_validate_json(
            payload,
            context={"parent_id": "cda840d2-1de0-4f31-bd49-b30dacd7e8b0"},
        )
        assert len(groups.Data) == 2

        assert groups.Data[0].Name == "Test Group"
        assert len(groups.Data[0].Collections) == 0

        assert groups.Data[1].Name == "Test Group 2"
        assert len(groups.Data[1].Collections) == 1


if __name__ == "__main__":
    unittest.main()
