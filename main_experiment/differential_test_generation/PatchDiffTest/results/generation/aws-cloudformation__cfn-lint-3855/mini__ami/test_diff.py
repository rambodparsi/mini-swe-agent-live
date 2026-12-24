from cfnlint.config import ConfigMixIn
from cfnlint.core import get_rules
from cfnlint.jsonschema import CfnTemplateValidator
from cfnlint.rules import Rules
from cfnlint.rules.conditions.EqualsIsUseful import EqualsIsUseful
from cfnlint.template import Template


def condition_template(operands):
    return Template(
        'condition.json',
        {
            'Parameters': {'Environment': {'Type': 'String'}},
            'Conditions': {'Check': {'Fn::Equals': operands}},
            'Resources': {
                'Handle': {'Type': 'AWS::CloudFormation::WaitConditionHandle'}
            },
        },
        ['us-east-1'],
    )


def test_equals_is_useful_unequal_literal_strings():
    """Patch 1 accepts unequal strings while Patch 2 reports all literal pairs."""
    errors = list(
        EqualsIsUseful().equals_is_useful(
            CfnTemplateValidator({}), {}, ['dev', 'prod'], {}
        )
    )
    assert len(errors) == 0


def test_RulesCollection_run_boolean_string_capitalization():
    """Patch 1 distinguishes true from 'True'; Patch 2 reports the literal pair."""
    rules = get_rules([], [], ['W8003'])
    matches = list(
        rules.run('condition.json', condition_template([True, 'True']))
    )
    assert [match.rule.id for match in matches if match.rule.id == 'W8003'] == []


def test_Rules_run_intrinsic_string_representation():
    """Only Patch 1 reports a Ref compared to its Python string representation."""
    rules = Rules.create_from_directory('src/cfnlint/rules')
    config = ConfigMixIn([], include_checks=['W8003'])
    matches = list(
        rules.run(
            'condition.json',
            condition_template([{'Ref': 'Environment'}, "{'Ref': 'Environment'}"]),
            config,
        )
    )
    assert [match.rule.id for match in matches if match.rule.id == 'W8003'] == ['W8003']
