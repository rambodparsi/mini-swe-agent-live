from cfnlint.config import ConfigMixIn
from cfnlint.jsonschema import CfnTemplateValidator
from cfnlint.rules import Rules, RulesCollection
from cfnlint.rules.conditions.EqualsIsUseful import EqualsIsUseful
from cfnlint.template import Template


def messages_from_public_interfaces(operands):
    rule = EqualsIsUseful()
    direct = [error.message for error in rule.equals_is_useful(
        CfnTemplateValidator({}), {}, operands, {}
    )]
    template = Template('diff.json', {
        'Conditions': {'Check': {'Fn::Equals': operands}},
        'Resources': {'Bucket': {'Type': 'AWS::S3::Bucket'}},
    }, ['us-east-1'])
    collection = RulesCollection(include_rules=['W8003'])
    collection.create_from_directory('src/cfnlint/rules')
    collection_messages = [
        match.message for match in collection.run('diff.json', template)
        if match.rule.id == 'W8003'
    ]
    rules = Rules.create_from_directory('src/cfnlint/rules')
    config = ConfigMixIn(cli_args=[], include_checks=['W8003'])
    rules_messages = [
        match.message for match in rules.run('diff.json', template, config)
        if match.rule.id == 'W8003'
    ]
    return tuple(
        [message.rsplit(' will always return ', 1)[-1] for message in messages]
        for messages in (direct, collection_messages, rules_messages)
    )


def test_equals_is_useful_and_run_second_boolean():
    """Distinguish second-Boolean normalization through all three interfaces."""
    assert messages_from_public_interfaces(['false', False]) == (
        ['True or False'], ['True or False'], ['True or False']
    )


def test_equals_is_useful_and_run_unequal_literals():
    """Distinguish added constant-false warnings through all three interfaces."""
    assert messages_from_public_interfaces(['left', 'right']) == (
        ['False'], ['False'], ['False']
    )
