import pytest

import tests.test_api_push_validate as push_tests
from tests.test_api_validate import LDAPDirectory
from privacyidea.lib.policy import set_policy, SCOPE, ACTION
from privacyidea.lib.realm import set_realm, set_default_realm
from privacyidea.lib.resolver import save_resolver


@pytest.fixture
def push_api():
    case_class = push_tests.PushAPITestCase
    case_class.setUpClass()
    case = case_class()
    case.setUp()
    try:
        yield case
    finally:
        case.tearDown()
        case_class.tearDownClass()


@push_tests.ldap3mock.activate
def test_policy_wrapper_push_enrollment_link_field(push_api):
    """Push enrollment exposes its URI as otpauth rather than link."""
    push_tests.ldap3mock.setLDAPDirectory(LDAPDirectory)
    save_resolver({
        'LDAPURI': 'ldap://localhost', 'LDAPBASE': 'o=test',
        'BINDDN': 'cn=manager,ou=example,o=test', 'BINDPW': 'ldaptest',
        'LOGINNAMEATTRIBUTE': 'cn', 'LDAPSEARCHFILTER': '(cn=*)',
        'USERINFO': '{"username":"cn","phone":"telephoneNumber",'
                    '"mobile":"mobile","email":"mail","surname":"sn",'
                    '"givenname":"givenName"}',
        'UIDTYPE': 'DN', 'resolver': 'catchall', 'type': 'ldapresolver',
    })
    set_realm('ldaprealm', resolvers=[{'name': 'catchall'}])
    set_default_realm('ldaprealm')
    set_policy('pol_passthru', scope=SCOPE.AUTH, action=ACTION.PASSTHRU)
    set_policy('pol_tokenlabel', scope=SCOPE.ENROLL,
               action='{}=Pushy'.format(ACTION.TOKENLABEL))
    set_policy('pol_multienroll', scope=SCOPE.AUTH,
               action='{}=push'.format(ACTION.ENROLL_VIA_MULTICHALLENGE))
    actions = push_tests.PUSH_ACTION
    set_policy('pol_push2', scope=SCOPE.ENROLL, action=','.join([
        '{}={}'.format(actions.FIREBASE_CONFIG, push_api.firebase_config_name),
        '{}={}'.format(actions.REGISTRATION_URL, push_tests.REGISTRATION_URL),
        '{}=1'.format(actions.SSL_VERIFY),
        '{}={}'.format(actions.TTL, push_tests.TTL),
    ]))
    push_tests.set_smsgateway(
        push_api.firebase_config_name,
        'privacyidea.lib.smsprovider.FirebaseProvider.FirebaseProvider',
        'myFB', push_tests.FB_CONFIG_VALS)
    with push_api.app.test_request_context(
            '/validate/check', method='POST',
            data={'user': 'alice', 'pass': 'alicepw'}):
        response = push_api.app.full_dispatch_request()
        challenge = response.json['detail']['multi_challenge'][0]
        assert challenge.get('otpauth', '').startswith('otpauth://pipush/Pushy?')
