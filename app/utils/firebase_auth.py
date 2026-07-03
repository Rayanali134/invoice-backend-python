import firebase_admin
from firebase_admin import credentials, auth as firebase_auth
import os

if not firebase_admin._apps:
    cred = credentials.Certificate(
        os.path.join(os.getcwd(), 'firebase-service-account.json')
    )
    firebase_admin.initialize_app(cred)


def verify_firebase_token(id_token):
    try:
        decoded_token = firebase_auth.verify_id_token(id_token)
        return {
            "uid":     decoded_token.get("uid"),
            "email":   decoded_token.get("email"),
            "name":    decoded_token.get("name", ""),
            "picture": decoded_token.get("picture", "")
        }
    except Exception as e:
        print(f"Firebase verify error: {e}")
        return None