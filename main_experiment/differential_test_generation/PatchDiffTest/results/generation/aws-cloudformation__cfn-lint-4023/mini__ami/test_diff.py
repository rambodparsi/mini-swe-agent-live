from jsonschema import Draft7Validator, validators

from cfnlint.context import Context
from cfnlint.rules.resources.iam.Permissions import Permissions


class CoercingPolicyValidator:
    """Compose an external validator with CloudFormation context metadata."""

    def __init__(self):
        checker = Draft7Validator.TYPE_CHECKER.redefine(
            "string", lambda checker, value: isinstance(value, (str, int))
        )
        validator_class = validators.extend(Draft7Validator, type_checker=checker)
        self.delegate = validator_class({})
        self.context = Context()

    def __getattr__(self, name):
        return getattr(self.delegate, name)


def test_Permissions_validate_numeric_action_with_coercing_validator():
    """Python's string guard skips an integer that a coercing validator accepts."""
    errors = list(Permissions().validate(CoercingPolicyValidator(), {}, 123, {}))
    assert errors == []
