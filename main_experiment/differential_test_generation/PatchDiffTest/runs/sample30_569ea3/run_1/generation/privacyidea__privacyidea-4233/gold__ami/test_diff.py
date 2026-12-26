from tests.base import MyApiTestCase
from tests import ldap3mock
from tests.test_api_validate import LDAPDirectory
from privacyidea.lib.policy import ACTION, SCOPE, set_policy
from privacyidea.lib.realm import set_realm, set_default_realm
from privacyidea.lib.resolver import save_resolver
from privacyidea.lib.smsprovider.SMSProvider import set_smsgateway
from privacyidea.lib.smsprovider.FirebaseProvider import FIREBASE_CONFIG
from privacyidea.lib.tokens.pushtoken import PUSH_ACTION


class TestPushPolicyWrapper(MyApiTestCase):
    @ldap3mock.activate
    def test_policy_wrapper_push_enrollment_url_field(self):
        """Push enrollment exposes its URL as link rather than otpauth."""
        ldap3mock.setLDAPDirectory(LDAPDirectory)
        save_resolver({
            'LDAPURI': 'ldap://localhost',
            'LDAPBASE': 'o=test',
            'BINDDN': 'cn=manager,ou=example,o=test',
            'BINDPW': 'ldaptest',
            'LOGINNAMEATTRIBUTE': 'cn',
            'LDAPSEARCHFILTER': '(cn=*)',
            'USERINFO': '{"username": "cn", "phone": "telephoneNumber", '
                        '"mobile": "mobile", "email": "mail", '
                        '"surname": "sn", "givenname": "givenName"}',
            'UIDTYPE': 'DN',
            'resolver': 'catchall',
            'type': 'ldapresolver',
        })
        set_realm('ldaprealm', resolvers=[{'name': 'catchall'}])
        set_default_realm('ldaprealm')
        set_policy('passthrough', scope=SCOPE.AUTH, action=ACTION.PASSTHRU)
        set_policy('push_enrollment', scope=SCOPE.AUTH,
                   action=ACTION.ENROLL_VIA_MULTICHALLENGE + '=push')
        set_policy('push_configuration', scope=SCOPE.ENROLL, action=','.join([
            PUSH_ACTION.FIREBASE_CONFIG + '=diff firebase',
            PUSH_ACTION.REGISTRATION_URL + '=http://test/ttype/push',
            PUSH_ACTION.SSL_VERIFY + '=1',
            PUSH_ACTION.TTL + '=10',
        ]))
        set_smsgateway('diff firebase',
                       'privacyidea.lib.smsprovider.FirebaseProvider.FirebaseProvider',
                       'myFB',
                       {FIREBASE_CONFIG.JSON_CONFIG: 'tests/testdata/firebase-test.json'})

        with self.app.test_request_context('/validate/check', method='POST',
                                           data={'user': 'alice', 'pass': 'alicepw'}):
            response = self.app.full_dispatch_request()
            self.assertEqual(response.status_code, 200)
            body = response.json
            self.assertEqual(body['result']['authentication'], 'CHALLENGE')
            detail = body['detail']
            challenge = detail['multi_challenge'][0]
            self.assertIn('link', challenge)
            self.assertNotIn('otpauth', challenge)
            self.assertIsInstance(challenge['link'], str)
            self.assertTrue(challenge['link'])
            self.assertEqual(detail['link'], challenge['link'])
            self.assertNotIn('otpauth', detail)
