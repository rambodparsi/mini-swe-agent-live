import cfnlint
from cfnlint.config import ConfigMixIn
from cfnlint.jsonschema import CfnTemplateValidator
from cfnlint.rules import Rules, RulesCollection
from cfnlint.rules.conditions.EqualsIsUseful import EqualsIsUseful
from cfnlint.template import Template


def condition_template(operands):
    return Template(
        'comparison.json',
        {
            'Conditions': {'Compare': {'Fn::Equals': operands}},
            'Resources': {
                'Wait': {
                    'Type': 'AWS::CloudFormation::WaitConditionHandle',
                    'Condition': 'Compare',
                }
            },
        },
        ['us-east-1'],
    )


def loaded_rules():
    return Rules.create_from_directory(cfnlint.__path__[0] + '/rules')


def test_equals_is_useful_intrinsic_string_collision():
    """Distinguish stringification equality from JSON/intrinsic equality."""
    operands = [{'Ref': 'Environment'}, "{'Ref': 'Environment'}"]
    errors = list(
        EqualsIsUseful().equals_is_useful(CfnTemplateValidator({}), {}, operands, {})
    )
    assert errors == []


def test_rules_collection_run_coerced_equal_diagnostic():
    """Distinguish the constant-true diagnostic for coercion-equal literals."""
    rules = RulesCollection(include_rules=['W8003'])
    rules.extend(list(loaded_rules().values()))
    matches = [
        match for match in rules.run('comparison.json', condition_template([1, '1']))
        if match.rule.id == 'W8003'
    ]
    assert len(matches) == 1
    assert matches[0].message.endswith(' will always return True')


def test_rules_run_unequal_literal_diagnostic():
    """Distinguish the constant-false diagnostic for unequal string literals."""
    rules = loaded_rules()
    config = ConfigMixIn(cli_args=[], include_checks=['W8003'])
    matches = [
        match for match in rules.run(
            'comparison.json', condition_template(['blue', 'green']), config
        )
        if match.rule.id == 'W8003'
    ]
    assert len(matches) == 1
    assert matches[0].message.endswith(' will always return False')
