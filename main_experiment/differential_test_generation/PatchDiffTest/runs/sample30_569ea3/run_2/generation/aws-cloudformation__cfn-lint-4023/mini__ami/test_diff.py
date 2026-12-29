"""Differences in the public IAM permission validator's type handling."""

from collections import UserString

from jsonschema import Draft7Validator, validators

from cfnlint.context import Context
from cfnlint.rules.resources.iam.Permissions import Permissions


class StringAwareValidator:
    """Compose an external JSON Schema validator with a CloudFormation context."""

    def __init__(self):
        checker = Draft7Validator.TYPE_CHECKER.redefine(
            "string", lambda checker, value: isinstance(value, (str, UserString))
        )
        validator_class = validators.extend(Draft7Validator, type_checker=checker)
        self.validator = validator_class({})
        self.context = Context()

    def is_type(self, instance, type_name):
        return self.validator.is_type(instance, type_name)


def test_permissions_validate_validator_defined_string():
    """Only Patch 2 validates a UserString accepted by the supplied type checker."""
    errors = list(
        Permissions().validate(
            StringAwareValidator(), {}, UserString("s3:NotARealPermission"), {}
        )
    )
    assert len(errors) == 1
