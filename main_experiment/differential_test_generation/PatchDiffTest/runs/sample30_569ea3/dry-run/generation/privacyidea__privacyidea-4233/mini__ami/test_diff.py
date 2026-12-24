from .base import MyApiTestCase
from . import ldap3mock
from .test_api_validate import LDAPDirectory
from privacyidea.lib.policy import ACTION, SCOPE, set_policy
from privacyidea.lib.realm import set_realm, set_default_realm
from privacyidea.lib.resolver import save_resolver
from privacyidea.lib.smsprovider.SMSProvider import set_smsgateway
from privacyidea.lib.smsprovider.FirebaseProvider import FIREBASE_CONFIG
from privacyidea.lib.tokens.pushtoken import PUSH_ACTION


class TestPushEnrollmentPolicyWrapper(MyApiTestCase):
    def configure_push_enrollment(self):
        ldap3mock.setLDAPDirectory(LDAPDirectory)
        save_resolver({
            'LDAPURI': 'ldap://localhost',
            'LDAPBASE': 'o=test',
            'BINDDN': 'cn=manager,ou=example,o=test',
            'BINDPW': 'ldaptest',
            'LOGINNAMEATTRIBUTE': 'cn',
            'LDAPSEARCHFILTER': '(cn=*)',
            'USERINFO': '{"username": "cn", "email": "mail"}',
            'UIDTYPE': 'DN',
            'resolver': 'catchall',
            'type': 'ldapresolver',
        })
        set_realm('ldaprealm', resolvers=[{'name': 'catchall'}])
        set_default_realm('ldaprealm')
        set_policy('pol_passthru', scope=SCOPE.AUTH, action=ACTION.PASSTHRU)
        set_policy('pol_multienroll', scope=SCOPE.AUTH,
                   action=ACTION.ENROLL_VIA_MULTICHALLENGE + '=push')
        set_smsgateway(
            'diff firebase',
            'privacyidea.lib.smsprovider.FirebaseProvider.FirebaseProvider',
            'myFB', {FIREBASE_CONFIG.JSON_CONFIG: 'tests/testdata/firebase-test.json'})
        set_policy('pol_push', scope=SCOPE.ENROLL, action=','.join([
            PUSH_ACTION.FIREBASE_CONFIG + '=diff firebase',
            PUSH_ACTION.REGISTRATION_URL + '=http://test/ttype/push',
            PUSH_ACTION.SSL_VERIFY + '=1',
            PUSH_ACTION.TTL + '=10',
        ]))

    @ldap3mock.activate
    def test_policy_wrapper_push_enrollment_uri_key(self):
        """Push enrollment exposes its URI as otpauth rather than link."""
        self.configure_push_enrollment()
        with self.app.test_request_context(
                '/validate/check', method='POST',
                data={'user': 'alice', 'pass': 'alicepw'}):
            response = self.app.full_dispatch_request()
            assert response.status_code == 200
            payload = response.json
            assert payload['result']['authentication'] == 'CHALLENGE'
            challenge = payload['detail']['multi_challenge'][0]
            assert challenge['type'] == 'push'
            assert 'otpauth' in challenge
            assert 'link' not in challenge
