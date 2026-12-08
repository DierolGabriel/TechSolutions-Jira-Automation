
import os
import re
import sys
import requests
from requests.auth import HTTPBasicAuth


# ======================================
# 1. Obtener datos de GitHub y Jira
# ======================================

jira_url = os.environ["https://pruebadierol.atlassian.net"]
jira_email = os.environ["JIRA_EMAIL"]
jira_token = os.environ["JIRA_API_TOKEN"]

reviewer_field = os.environ["JIRA_REVIEWER_FIELD_ID"]
reviewer_account = os.environ["JIRA_REVIEWER_ACCOUNT_ID"]

branch = os.environ["BRANCH_NAME"]
message = os.environ.get("COMMIT_MESSAGE", "")
author = os.environ.get("COMMIT_AUTHOR", "Desconocido")
commit_url = os.environ.get("COMMIT_URL", "")
commit_sha = os.environ.get("COMMIT_SHA", "")


# ======================================
# 2. Detectar la clave del ticket
# ======================================

pattern = r"\b([A-Z][A-Z0-9]+-\d+)\b"

branch_match = re.search(pattern, branch)
message_match = re.search(pattern, message)

match = branch_match or message_match

if not match:
    print("No se encontró una clave de Jira.")
    print("No se modificará ningún ticket.")
    sys.exit(0)

issue_key = match.group(1)

print(f"Ticket detectado: {issue_key}")


# ======================================
# 3. Configurar autenticación
# ======================================

auth = HTTPBasicAuth(jira_email, jira_token)

headers = {
    "Accept": "application/json",
    "Content-Type": "application/json"
}


def jira_request(method, endpoint, **kwargs):
    url = f"{jira_url.rstrip('/')}/rest/api/3/{endpoint.lstrip('/')}"

    print("Consultando Jira:", url)

    response = requests.request(
        method,
        url,
        auth=auth,
        headers=headers,
        timeout=30,
        **kwargs
    )

    if not response.ok:
        raise RuntimeError(
            f"Error Jira {response.status_code}: "
            f"{response.text}"
        )

    return response


# ======================================
# 4. Crear comentario en Jira
# ======================================

comment = {
    "body": {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [
                    {
                        "type": "text",
                        "text": "Nuevo commit detectado en GitHub."
                    }
                ]
            },
            {
                "type": "paragraph",
                "content": [
                    {
                        "type": "text",
                        "text": f"Autor: {author}"
                    }
                ]
            },
            {
                "type": "paragraph",
                "content": [
                    {
                        "type": "text",
                        "text": f"Rama: {branch}"
                    }
                ]
            },
            {
                "type": "paragraph",
                "content": [
                    {
                        "type": "text",
                        "text": f"Mensaje: {message}"
                    }
                ]
            },
            {
                "type": "paragraph",
                "content": [
                    {
                        "type": "text",
                        "text": f"Commit: {commit_sha}"
                    }
                ]
            },
            {
                "type": "paragraph",
                "content": [
                    {
                        "type": "text",
                        "text": f"Enlace: {commit_url}",
                        "marks": [
                            {
                                "type": "link",
                                "attrs": {"href": commit_url}
                            }
                        ]
                    }
                ]
            }
        ]
    }
}

jira_request(
    "POST",
    f"issue/{issue_key}/comment",
    json=comment
)

print("Comentario agregado correctamente.")


# ======================================
# 5. Cambiar estado a Code Review
# ======================================

response = jira_request(
    "GET",
    f"issue/{issue_key}/transitions"
)

transitions = response.json()["transitions"]

transition = next(
    (
        item for item in transitions
        if item["name"].lower() == "code review"
        or item["to"]["name"].lower() == "code review"
    ),
    None
)

if transition is None:
    raise RuntimeError(
        "No existe una transición disponible hacia Code Review."
    )

jira_request(
    "POST",
    f"issue/{issue_key}/transitions",
    json={
        "transition": {
            "id": transition["id"]
        }
    }
)

print("Ticket movido a Code Review.")


# ======================================
# 6. Asignar Code Reviewer
# ======================================

jira_request(
    "PUT",
    f"issue/{issue_key}",
    json={
        "fields": {
            reviewer_field: {
                "accountId": reviewer_account
            }
        }
    }
)

print("Code Reviewer asignado correctamente.")
print("Automatización finalizada.")
