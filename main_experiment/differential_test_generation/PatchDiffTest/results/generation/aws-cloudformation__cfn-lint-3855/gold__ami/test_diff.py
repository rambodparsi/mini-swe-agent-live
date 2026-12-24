"""Behavioral differences in the EqualsIsUseful rule and its public runners."""

import cfnlint.rules
from cfnlint.config import ConfigMixIn
from cfnlint.jsonschema import CfnTemplateValidator
from cfnlint.rules import Rules, RulesCollection
from cfnlint.rules.conditions.EqualsIsUseful import EqualsIsUseful
from cfnlint.template import Template


def test_equals_is_useful_second_boolean():
    """A false second operand exposes the retained normalization bug."""
    errors = list(
        EqualsIsUseful().equals_is_useful(
            CfnTemplateValidator({}), {}, ["", False], {}
        )
    )
    assert len(errors) == 1
    assert errors[0].message == "['', False] will always return False"


def test_rules_collection_run_unequal_literals():
    """Only Patch 2 warns about distinct nonboolean scalar literals."""
    rules = RulesCollection(include_rules=["W8003"])
    rules.create_from_directory(cfnlint.rules.__path__[0])
    template = Template(
        "literal.yaml",
        {
            "Conditions": {"Different": {"Fn::Equals": ["alpha", "beta"]}},
            "Resources": {"Bucket": {"Type": "AWS::S3::Bucket"}},
        },
        ["us-east-1"],
    )
    matches = [
        match for match in rules.run("literal.yaml", template)
        if match.rule.id == "W8003"
    ]
    assert len(matches) == 0


def test_rules_run_equal_literal_message():
    """Equal literals have a definite-true diagnostic only in Patch 2."""
    rules = Rules.create_from_directory(cfnlint.rules.__path__[0])
    config = ConfigMixIn([], include_checks=["W8003"])
    template = Template(
        "equal.yaml",
        {
            "Conditions": {"Same": {"Fn::Equals": [1, "1"]}},
            "Resources": {"Bucket": {"Type": "AWS::S3::Bucket"}},
        },
        ["us-east-1"],
    )
    matches = [
        match for match in rules.run("equal.yaml", template, config)
        if match.rule.id == "W8003"
    ]
    assert len(matches) == 1
    assert matches[0].message == "['1', 1] will always return True"
