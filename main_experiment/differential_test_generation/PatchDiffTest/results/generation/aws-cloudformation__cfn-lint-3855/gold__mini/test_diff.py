from cfnlint.config import ConfigMixIn
from cfnlint.core import get_rules
from cfnlint.jsonschema import CfnTemplateValidator
from cfnlint.rules import Rules
from cfnlint.rules.conditions.EqualsIsUseful import EqualsIsUseful
from cfnlint.template import Template


def test_equals_is_useful_mixed_literals_constant_true():
    """Mixed numeric/string equality has a specific True diagnostic only in Patch 1."""
    errors = list(EqualsIsUseful().equals_is_useful(
        CfnTemplateValidator({}), {}, [1, "1"], {}
    ))
    assert [error.message for error in errors] == [
        "[1, '1'] will always return True"
    ]


def test_rules_collection_run_unequal_literals_constant_false():
    """Collection validation reports specifically False for unequal literals in Patch 1."""
    rules = get_rules([], [], ["W8003"])
    cfn = Template("literal.json", {
        "Conditions": {"Choice": {"Fn::Equals": ["left", "right"]}},
        "Resources": {"Bucket": {"Type": "AWS::S3::Bucket"}},
    }, ["us-east-1"])
    matches = [m for m in rules.run("literal.json", cfn) if m.rule.id == "W8003"]
    assert [m.message for m in matches] == [
        "['left', 'right'] will always return False"
    ]


def test_rules_run_reference_representation_is_not_literal_equality():
    """The configured runner avoids the Ref/string false positive only in Patch 2."""
    rules = Rules()
    rules.extend(list(get_rules([], [], ["W8003"])))
    cfn = Template("reference.json", {
        "Parameters": {"Env": {"Type": "String"}},
        "Conditions": {
            "Choice": {"Fn::Equals": [{"Ref": "Env"}, "{'Ref': 'Env'}"]}
        },
        "Resources": {"Bucket": {"Type": "AWS::S3::Bucket"}},
    }, ["us-east-1"])
    config = ConfigMixIn(cli_args=[], include_checks=["W8003"])
    matches = [m for m in rules.run("reference.json", cfn, config)
               if m.rule.id == "W8003"]
    assert matches == []
