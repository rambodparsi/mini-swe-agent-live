"""Public-interface probes for the two equivalent permission guards."""
from importlib.resources import files

from cfnlint.config import ConfigMixIn
from cfnlint.jsonschema import StandardValidator
from cfnlint.rules import Rules, RulesCollection
from cfnlint.rules.resources.iam.Permissions import Permissions
from cfnlint.template import Template


class ActionString(str):
    """A string subclass, as also used by decoded template strings."""


def policy_template():
    return Template("permissions.json", {"Resources": {"Policy": {
        "Type": "AWS::IAM::Policy", "Properties": {
            "PolicyName": "Example", "Roles": ["ExampleRole"],
            "PolicyDocument": {"Version": "2012-10-17", "Statement": [{
                "Effect": "Allow", "Resource": "*",
                "Action": ["s3:GetObject", 42, {"Ref": "AWS::NoValue"}, "invalid"],
            }]},
        },
    }}}, ["us-east-1"])


def test_Permissions_validate_action_types():
    """Compare guard outcomes for strings, subclasses, and non-string actions."""
    rule = Permissions()
    validator = StandardValidator({})
    values = ["s3:GetObject", ActionString("s3:GetObject"), "invalid", "*",
              42, 1.5, True, None, {}, [42, "s3:GetObject"]]
    result = [[e.message for e in rule.validate(validator, {}, v, {})] for v in values]
    assert result == [
        [], [],
        ["'invalid' is not a valid action. Must be of the form service:action or '*'"] ,
        [], [], [], [], [], [], [],
    ]


def test_RulesCollection_run_mixed_actions():
    """Compare schema and permission errors for mixed-type policy actions."""
    rules = RulesCollection(include_rules=["W3037"])
    rules.create_from_directory(str(files("cfnlint.rules")))
    result = [(m.rule.id, m.message) for m in rules.run("permissions.json", policy_template())]
    assert result == [(
        "W3037",
        "'invalid' is not a valid action. Must be of the form service:action or '*'",
    )]


def test_Rules_run_mixed_actions():
    """Compare filtered rule results for malformed and non-string actions."""
    rules = Rules.create_from_directory(str(files("cfnlint.rules")))
    config = ConfigMixIn([], include_checks=["W3037"])
    result = [(m.rule.id, m.message) for m in rules.run("permissions.json", policy_template(), config)]
    assert result == [(
        "W3037",
        "'invalid' is not a valid action. Must be of the form service:action or '*'",
    )]
