from tests.base import MyApiTestCase
from tests import ldap3mock
from privacyidea.lib.policy import SCOPE, ACTION, set_policy
from privacyidea.lib.realm import set_realm, set_default_realm
from privacyidea.lib.resolver import save_resolver
from privacyidea.lib.smsprovider.SMSProvider import set_smsgateway
from privacyidea.lib.smsprovider.FirebaseProvider import FIREBASE_CONFIG
from privacyidea.lib.tokens.pushtoken import PUSH_ACTION


class TestPushPolicyWrapper(MyApiTestCase):
    @ldap3mock.activate
    def test_policy_wrapper_push_enrollment_link(self):
        """Push enrollment exposes its URI as link in Patch 1, not otpauth."""
        ldap3mock.setLDAPDirectory([
            {"dn": "cn=alice,ou=example,o=test", "attributes": {
                "cn": "alice", "sn": "Cooper", "givenName": "Alice",
                "userPassword": "alicepw", "email": "alice@test.com"}},
            {"dn": "cn=manager,ou=example,o=test", "attributes": {
                "cn": "manager", "userPassword": "ldaptest"}},
        ])
        save_resolver({
            "LDAPURI": "ldap://localhost", "LDAPBASE": "o=test",
            "BINDDN": "cn=manager,ou=example,o=test", "BINDPW": "ldaptest",
            "LOGINNAMEATTRIBUTE": "cn", "LDAPSEARCHFILTER": "(cn=*)",
            "USERINFO": '{"username":"cn", "email":"email"}',
            "UIDTYPE": "DN", "resolver": "catchall", "type": "ldapresolver",
        })
        set_realm("ldaprealm", resolvers=[{"name": "catchall"}])
        set_default_realm("ldaprealm")
        set_policy("passthrough", scope=SCOPE.AUTH, action=ACTION.PASSTHRU)
        set_policy("enroll_push", scope=SCOPE.AUTH,
                   action=ACTION.ENROLL_VIA_MULTICHALLENGE + "=push")
        set_policy("push_config", scope=SCOPE.ENROLL, action=",".join([
            PUSH_ACTION.FIREBASE_CONFIG + "=diff firebase",
            PUSH_ACTION.REGISTRATION_URL + "=http://test/ttype/push",
            PUSH_ACTION.SSL_VERIFY + "=1", PUSH_ACTION.TTL + "=10",
        ]))
        set_smsgateway("diff firebase",
                       "privacyidea.lib.smsprovider.FirebaseProvider.FirebaseProvider",
                       "test gateway", {FIREBASE_CONFIG.JSON_CONFIG:
                                        "tests/testdata/firebase-test.json"})
        with self.app.test_request_context(
                "/validate/check", method="POST",
                data={"user": "alice", "pass": "alicepw"}):
            response = self.app.full_dispatch_request()
            challenge = response.json["detail"]["multi_challenge"][0]
            assert "link" in challenge
