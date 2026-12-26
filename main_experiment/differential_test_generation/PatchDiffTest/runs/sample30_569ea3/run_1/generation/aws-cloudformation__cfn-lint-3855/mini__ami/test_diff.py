"""Behavioral differences in constant Fn::Equals diagnostics."""

import cfnlint.rules
from cfnlint.config import ConfigMixIn
from cfnlint.jsonschema import CfnTemplateValidator
from cfnlint.rules import Rules, RulesCollection
from cfnlint.rules.conditions.EqualsIsUseful import EqualsIsUseful
from cfnlint.template import Template


def condition_template(operands):
    return Template(
        'diff.json',
        {
            'Parameters': {'Stage': {'Type': 'String'}},
            'Conditions': {'Check': {'Fn::Equals': operands}},
            'Resources': {
                'Wait': {
                    'Type': 'AWS::CloudFormation::WaitConditionHandle',
                    'Condition': 'Check',
                }
            },
        },
        ['us-east-1'],
    )


def collection_matches(operands):
    rules = RulesCollection(include_rules=['W8003'])
    rules.create_from_directory(next(iter(cfnlint.rules.__path__)))
    return [
        match for match in rules.run('diff.json', condition_template(operands))
        if match.rule.id == 'W8003'
    ]


def rules_matches(operands):
    rules = Rules.create_from_directory(next(iter(cfnlint.rules.__path__)))
    config = ConfigMixIn([], include_checks=['W8003'])
    return [
        match for match in rules.run('diff.json', condition_template(operands), config)
        if match.rule.id == 'W8003'
    ]


def test_equals_is_useful_unequal_literals():
    """Patch 2 reports unequal literal strings, unlike Patch 1."""
    errors = list(EqualsIsUseful().equals_is_useful(
        CfnTemplateValidator({}), {}, ['red', 'blue'], {}
    ))
    assert len(errors) == 1


def test_equals_is_useful_intrinsic_string():
    """Patch 1 compares an intrinsic's string form, unlike Patch 2."""
    errors = list(EqualsIsUseful().equals_is_useful(
        CfnTemplateValidator({}), {}, [{'Ref': 'Stage'}, "{'Ref': 'Stage'}"], {}
    ))
    assert len(errors) == 1


def test_RulesCollection_run_unequal_literals():
    """Patch 2 surfaces W8003 for unequal literals through RulesCollection.run."""
    assert len(collection_matches(['red', 'blue'])) == 1


def test_RulesCollection_run_intrinsic_string():
    """Only Patch 1 surfaces the string-fallback W8003 through RulesCollection.run."""
    assert len(collection_matches([{'Ref': 'Stage'}, "{'Ref': 'Stage'}"])) == 1


def test_Rules_run_unequal_literals():
    """Patch 2 surfaces W8003 for unequal literals through Rules.run."""
    assert len(rules_matches(['red', 'blue'])) == 1


def test_Rules_run_intrinsic_string():
    """Only Patch 1 surfaces the string-fallback W8003 through Rules.run."""
    assert len(rules_matches([{'Ref': 'Stage'}, "{'Ref': 'Stage'}"])) == 1
