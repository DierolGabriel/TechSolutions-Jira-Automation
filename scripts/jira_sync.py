name: Jira sync

on:
  push:
    branches: ['**']

jobs:
  jira:
    if: ${{ !github.event.deleted }}
    runs-on: ubuntu-latest
    defaults:
      run:
        shell: bash
    env:
      JIRA_BASE_URL: ${{ secrets.JIRA_BASE_URL }}
      JIRA_USER_EMAIL: ${{ secrets.JIRA_USER_EMAIL }}
      JIRA_API_TOKEN: ${{ secrets.JIRA_API_TOKEN }}
      JIRA_REVIEWER_ACCOUNT_ID: ${{ secrets.JIRA_REVIEWER_ACCOUNT_ID }}
      JIRA_REVIEWER_FIELD_ID: ${{ secrets.JIRA_REVIEWER_FIELD_ID }}
    steps:
      - name: Detectar clave del ticket
        id: key
        env:
          BRANCH: ${{ github.ref_name }}
          MESSAGE: ${{ github.event.head_commit.message }}
        run: |
          KEY=$(printf '%s\n%s' "$BRANCH" "$MESSAGE" | grep -oE '[A-Z][A-Z0-9]+-[0-9]+' | head -n 1 || true)
          if [ -z "$KEY" ]; then
            echo "Sin clave de ticket, no se modifica nada."
            echo "found=false" >> "$GITHUB_OUTPUT"
          else
            echo "found=true" >> "$GITHUB_OUTPUT"
            echo "key=$KEY" >> "$GITHUB_OUTPUT"
          fi


      - name: Comentar en el ticket
        if: steps.key.outputs.found == 'true'
        env:
          KEY: ${{ steps.key.outputs.key }}
          AUTHOR: ${{ github.event.head_commit.author.name }}
          BRANCH: ${{ github.ref_name }}
          MESSAGE: ${{ github.event.head_commit.message }}
          URL: ${{ github.event.head_commit.url }}
        run: |
          BODY=$(printf 'Commit subido a GitHub\nAutor: %s\nRama: %s\nMensaje: %s\nEnlace: %s' \
            "$AUTHOR" "$BRANCH" "$MESSAGE" "$URL")
          jq -n --arg body "$BODY" '{body: $body}' | curl --fail-with-body -sS -X POST \
            -u "$JIRA_USER_EMAIL:$JIRA_API_TOKEN" \
            -H "Content-Type: application/json" \
            --data @- \
            "$JIRA_BASE_URL/rest/api/2/issue/$KEY/comment"

      - name: Mover a Code Review
        if: steps.key.outputs.found == 'true'
        env:
          KEY: ${{ steps.key.outputs.key }}
        run: |
          TID=$(curl --fail-with-body -sS \
            -u "$JIRA_USER_EMAIL:$JIRA_API_TOKEN" \
            -H "Accept: application/json" \
            "$JIRA_BASE_URL/rest/api/2/issue/$KEY/transitions" \
            | jq -r '.transitions[] | select(.to.name == "Code Review") | .id' | head -n 1)
          if [ -z "$TID" ]; then
            echo "::warning::No hay transicion disponible hacia Code Review para $KEY"
            exit 0
          fi
          jq -n --arg id "$TID" '{transition: {id: $id}}' | curl --fail-with-body -sS -X POST \
            -u "$JIRA_USER_EMAIL:$JIRA_API_TOKEN" \
            -H "Content-Type: application/json" \
            --data @- \
            "$JIRA_BASE_URL/rest/api/2/issue/$KEY/transitions"

      - name: Asignar Code Reviewer
        if: steps.key.outputs.found == 'true'
        env:
          KEY: ${{ steps.key.outputs.key }}
        run: |
          jq -n --arg f "$JIRA_REVIEWER_FIELD_ID" --arg id "$JIRA_REVIEWER_ACCOUNT_ID" \
            '{fields: {($f): {accountId: $id}}}' | curl --fail-with-body -sS -X PUT \
            -u "$JIRA_USER_EMAIL:$JIRA_API_TOKEN" \
            -H "Content-Type: application/json" \
            --data @- \
            "$JIRA_BASE_URL/rest/api/2/issue/$KEY"