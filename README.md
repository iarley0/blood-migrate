# blood-migrate

CLI em Blood para planejar e aplicar upgrades de pacotes Blood. Ele encadeia `blood rewrite` com regras extraídas de `api-diff.txt`, valida alterações com `blood check --json` e mantém os casos sem correspondência precisa para revisão manual.

## Requisitos e instalação

Use Blood 0.0.30 ou mais recente. Para compilar um executável chamado `blood-migrate`:

```sh
blood pkg fetch
blood check
blood lint
blood test
blood build --opt 1 -o blood-migrate
python3 tests/e2e.py ./blood-migrate
```

Coloque o executável em um diretório no `PATH` para chamar `blood-migrate` de outros projetos.

## Uso

```sh
# Preview: mostra um diff unificado e não grava arquivos
blood-migrate plan --to 0.0.30 --path ./meu-pacote

# Migra; exige árvore Git limpa, salvo com --allow-dirty
blood-migrate apply --to 0.0.30 --path ./meu-pacote

# Imprime o relatório em JSON
blood-migrate apply --to 0.0.30 --path ./meu-pacote --json

# Resume as regras encontradas nos arquivos locais
blood-migrate diff --from 0.0.26 --to 0.0.30 --api-diff ./api-diff.txt
```

`--from` pode ser omitido quando a raiz tem `toolchain:` em `package.blood` ou `workspace.blood`. `plan` e `apply --dry-run` só mostram o plano. `apply` executa `blood rewrite --apply` antes das regras locais, a menos que receba `--no-native-rewrite`. `--max-passes` limita as verificações (padrão: 5). `--allow-dirty` libera a execução quando o Git reporta alterações locais ou não está disponível.

Sem `--api-diff` e `--upgrade-md`, o programa procura cada `api-diff.txt` nas toolchains instaladas em `~/.blood/toolchains/vVERSION/share/migrations/`, depois no cache `~/.cache/blood-migrate/vVERSION/` e, se necessário, baixa o artefato da release oficial do Blood. Downloads exigem `curl` e são guardados no cache. `--offline` usa somente toolchains instaladas e o cache; se faltar um diff intermediário, o comando termina com código `2`. Um `--api-diff` local substitui a busca pelos diffs da cadeia.

## Como as alterações são escolhidas

O formato atual de `blood check --json` guarda diagnósticos como strings com arquivo, linha e coluna; não fornece byte spans. O planejador só cria uma edição quando o token na posição reportada corresponde ao símbolo antigo do `api-diff`. Renomes de símbolo, módulo e variante de enum podem gerar edições; mudanças de assinatura, símbolos removidos, formatos desconhecidos e posições ambíguas ficam no relatório manual.

No modo `apply`, cada arquivo editado é rechecado. O arquivo volta ao conteúdo original se a checagem não reduzir os diagnósticos ou se mantiver a contagem sem remover o diagnóstico alvo. Se a primeira correção revelar outro erro na mesma contagem, o programa o trata como novo e reverte o arquivo. O pin existente é atualizado para `--to` quando `--no-native-rewrite` é usado; com o rewrite nativo, o compilador atualiza o manifesto.

O wrapper de processo define `BLOOD_TOOLCHAIN=local` via `env`, então a execução atual requer um ambiente POSIX. Todos os diffs das versões intermediárias são necessários para completar a migração.

Os códigos de saída são `0` para uma migração limpa, `1` quando ainda há revisão manual e `2` para uso inválido, árvore Git bloqueada ou falha de ferramenta.
