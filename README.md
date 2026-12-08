# TechSolutions Jira Automation

Pipeline de GitHub Actions que actualiza un ticket de Jira de forma automatica cuando se sube un commit (`push`) a una rama cuyo nombre o mensaje de commit incluye la clave del ticket (por ejemplo `TS-1`).

## Que hace el pipeline

Al hacer `push` en cualquier rama, el workflow (en `.github/workflows/`) ejecuta `scripts/jira_sync.py`, que:

1. Detecta la clave del ticket (formato `ABC-123`) en el nombre de la rama o, si no esta ahi, en el mensaje del commit.
2. Agrega un comentario al ticket con el autor, la rama, el mensaje y el enlace del commit.
3. Mueve el ticket al estado **Code Review**.
4. Asigna el campo **Code Reviewer** (tipo usuario) a la persona configurada.

Si no se encuentra ninguna clave de ticket, el pipeline termina sin errores y no modifica ningun ticket en Jira.

## Convencion de ramas

La clave del ticket debe ir en mayusculas y puede estar en la rama o en el commit:

```
feature/TS-1-descripcion
```

## Secrets necesarios

Se configuran en GitHub en Settings > Secrets and variables > Actions. Aqui solo se listan los nombres; los valores nunca se guardan en el repositorio.

| Secret | Contenido |
| --- | --- |
| `JIRA_BASE_URL` | URL del sitio de Jira, sin barra final (formato `https://sitio.atlassian.net`) |
| `JIRA_USER_EMAIL` | Correo de la cuenta de Atlassian duena del token |
| `JIRA_API_TOKEN` | API token de Atlassian de esa cuenta |
| `JIRA_REVIEWER_ACCOUNT_ID` | `accountId` del usuario que se asigna como Code Reviewer |
| `JIRA_REVIEWER_FIELD_ID` | Id del campo personalizado Code Reviewer (formato `customfield_XXXXX`) |

## Requisitos en Jira

- Un proyecto con al menos un ticket.
- Un estado llamado **Code Review**, con una transicion disponible hacia el desde el estado actual del ticket.
- Un campo personalizado **Code Reviewer** (tipo usuario) incluido en la pantalla de edicion de los tickets.

## Como probarlo

Con clave de ticket (modifica el ticket):

```bash
git checkout -b feature/TS-1-prueba
git commit --allow-empty -m "TS-1 prueba del pipeline"
git push -u origin feature/TS-1-prueba
```

Sin clave de ticket (el pipeline termina sin cambios en Jira):

```bash
git checkout -b feature/sin-ticket
git commit --allow-empty -m "cambio sin ticket"
git push -u origin feature/sin-ticket
```

## Seguridad

Ninguna credencial esta escrita en el codigo. Todos los datos sensibles se leen desde GitHub Secrets mediante variables de entorno durante la ejecucion.
