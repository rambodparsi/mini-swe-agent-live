"""Behavioral differences in constant Fn::Equals diagnostics."""

from cfnlint.config import ConfigMixIn
from cfnlint.core import get_rules
from cfnlint.jsonschema import CfnTemplateValidator
from cfnlint.rules import Rules
from cfnlint.rules.conditions.EqualsIsUseful import EqualsIsUseful
from cfnlint.template import Template


def condition_template(operands):
    return Template(
        'equals.yaml',
        {
            'Parameters': {'Stage': {'Type': 'String'}},
            'Conditions': {'Check': {'Fn::Equals': operands}},
            'Resources': {'Bucket': {'Type': 'AWS::S3::Bucket'}},
        },
        ['us-east-1'],
    )


def test_equals_is_useful_unequal_literals():
    """Patch 2 warns for unequal literal strings while Patch 1 does not."""
    errors = list(EqualsIsUseful().equals_is_useful(
        CfnTemplateValidator({}), {}, ['blue', 'green'], {}
    ))
    assert len(errors) == 1


def test_equals_is_useful_expression_string():
    """Only Patch 1 compares an intrinsic's string representation to a literal."""
    errors = list(EqualsIsUseful().equals_is_useful(
        CfnTemplateValidator({}), {}, [{'Ref': 'Stage'}, "{'Ref': 'Stage'}"], {}
    ))
    assert len(errors) == 1


def test_rules_collection_run_unequal_literals():
    """Patch 2 surfaces W8003 for unequal literals through RulesCollection.run."""
    rules = get_rules([], [], ['W8003'])
    matches = rules.run('equals.yaml', condition_template(['blue', 'green']))
    assert len([m for m in matches if m.rule.id == 'W8003']) == 1


def test_rules_collection_run_expression_string():
    """Only Patch 1 surfaces the expression/string warning through RulesCollection.run."""
    rules = get_rules([], [], ['W8003'])
    matches = rules.run(
        'equals.yaml', condition_template([{'Ref': 'Stage'}, "{'Ref': 'Stage'}"])
    )
    assert len([m for m in matches if m.rule.id == 'W8003']) == 1


def test_rules_run_unequal_literals():
    """Patch 2 surfaces W8003 for unequal literals through Rules.run."""
    rules = Rules.create_from_directory('src/cfnlint/rules')
    matches = rules.run(
        'equals.yaml', condition_template(['blue', 'green']),
        ConfigMixIn(include_checks=['W8003']),
    )
    assert len([m for m in matches if m.rule.id == 'W8003']) == 1


def test_rules_run_expression_string():
    """Only Patch 1 surfaces the expression/string warning through Rules.run."""
    rules = Rules.create_from_directory('src/cfnlint/rules')
    matches = rules.run(
        'equals.yaml', condition_template([{'Ref': 'Stage'}, "{'Ref': 'Stage'}"]),
        ConfigMixIn(include_checks=['W8003']),
    )
    assert len([m for m in matches if m.rule.id == 'W8003']) == 1
