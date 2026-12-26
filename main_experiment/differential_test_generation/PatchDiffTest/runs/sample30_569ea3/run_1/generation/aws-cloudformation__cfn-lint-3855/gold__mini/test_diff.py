"""Behavioral differences in constant-condition diagnostics."""
from importlib_resources import files

from cfnlint.config import ConfigMixIn
from cfnlint.jsonschema import CfnTemplateValidator
from cfnlint.rules import Rules, RulesCollection
from cfnlint.rules.conditions.EqualsIsUseful import EqualsIsUseful
from cfnlint.template import Template


def condition_template(operands):
    return Template(
        'test.yaml',
        {
            'Parameters': {'Name': {'Type': 'String'}},
            'Conditions': {'Check': {'Fn::Equals': operands}},
            'Resources': {'Bucket': {'Type': 'AWS::S3::Bucket'}},
        },
        ['us-east-1'],
    )


def test_equals_is_useful_normalized_literal_message():
    """Coercion-equal literals get a generic rather than definite-true message."""
    errors = list(EqualsIsUseful().equals_is_useful(
        CfnTemplateValidator({}), {}, [1, '1'], {}
    ))
    assert [e.message for e in errors] == [
        "[1, '1'] will always return True or False"
    ]


def test_rulescollection_run_unequal_literal_message():
    """Unequal literals get a generic rather than definite-false warning."""
    rules = RulesCollection()
    rules.create_from_directory(str(files('cfnlint').joinpath('rules')))
    matches = rules.run('test.yaml', condition_template(['left', 'right']))
    messages = [m.message for m in matches if m.rule.id == 'W8003']
    assert messages == [
        "['left', 'right'] will always return True or False"
    ]


def test_rules_run_intrinsic_and_its_string_representation():
    """An intrinsic and its string representation are not both constant operands."""
    rules = Rules.create_from_directory(str(files('cfnlint').joinpath('rules')))
    matches = rules.run(
        'test.yaml',
        condition_template([{'Ref': 'Name'}, "{'Ref': 'Name'}"]),
        ConfigMixIn([]),
    )
    messages = [m.message for m in matches if m.rule.id == 'W8003']
    assert messages == []
