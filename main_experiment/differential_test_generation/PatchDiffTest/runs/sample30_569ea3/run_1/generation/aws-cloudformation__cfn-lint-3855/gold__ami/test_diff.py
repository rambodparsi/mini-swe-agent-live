from cfnlint.config import ConfigMixIn
from cfnlint.core import get_rules
from cfnlint.jsonschema import CfnTemplateValidator
from cfnlint.rules import Rules
from cfnlint.rules.conditions.EqualsIsUseful import EqualsIsUseful
from cfnlint.template import Template


def template_for(operands):
    return Template(
        'sample.json',
        {
            'Parameters': {'Env': {'Type': 'String'}},
            'Conditions': {'Check': {'Fn::Equals': operands}},
            'Resources': {},
        },
        ['us-east-1'],
    )


def test_equals_is_useful_boolean_second_operand():
    """A boolean second operand receives different constant-result classifications."""
    errors = list(EqualsIsUseful().equals_is_useful(
        CfnTemplateValidator({}), {}, ['true', True], {}
    ))
    assert [e.message for e in errors] == [
        "['true', True] will always return False"
    ]


def test_rules_collection_run_unequal_literals():
    """Only Patch 2 warns when two scalar literals differ."""
    rules = get_rules([], [], ['W8003'])
    matches = list(rules.run('sample.json', template_for(['left', 'right'])))
    assert [m.message for m in matches if m.rule.id == 'W8003'] == [
        "['left', 'right'] will always return False"
    ]


def test_rules_run_coercion_equal_literals():
    """Coercion-equal literals receive a precise rather than generic constant warning."""
    rules = Rules(get_rules([], [], ['W8003']).rules)
    config = ConfigMixIn([], include_checks=['W8003'])
    matches = list(rules.run(
        'sample.json', template_for([1, '1']), config
    ))
    assert [m.message for m in matches if m.rule.id == 'W8003'] == [
        "['1', 1] will always return True"
    ]
