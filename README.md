# NO PLAY! sports no Bluesky — sem créditos, sem mensalidade

Rota direta na API oficial do Bluesky, rodando no GitHub Actions.
Repositório **público** = minutos de Actions grátis e sem teto mensal.
O Bluesky em si não cobra por post; só tem limite técnico alto
(milhares de posts por dia), muito acima de 1 a cada 10 minutos.

## O que você faz uma única vez

1. **No Bluesky:** Configurações → Privacidade e segurança → Senhas de aplicativo
   → Adicionar senha de aplicativo, nome `noplaysports-bot`.
   Copie a senha gerada (`xxxx-xxxx-xxxx-xxxx`). Não é a sua senha principal
   e dá para apagar quando quiser. Não mande essa senha no chat.
2. **No GitHub:** crie uma conta grátis (se ainda não tiver) e um repositório
   **público** chamado `noplaysports-bluesky`. Suba os arquivos deste pacote
   (o NUTIN pode fazer essa parte com você pelo navegador).
3. **No repositório:** Settings → Secrets and variables → Actions → New repository secret.
   Crie dois segredos:
   - `BSKYU` — seu @ do Bluesky sem o @ (ex.: `noplaysports.bsky.social`)
   - `BSKYS` — a senha de aplicativo do passo 1
4. **Token para o NUTIN disparar:** GitHub → Settings (da sua conta) →
   Developer settings → Fine-grained tokens → Generate new token.
   Acesso só a este repositório, permissão **Actions: Read and write**.
   Cole esse token no link seguro que o NUTIN enviar — nunca no chat.

## Como funciona depois

A cada rodada, o NUTIN escolhe a notícia (mesmas travas do Telegram:
data de hoje, link novo, fonte original, sem repetir fato), monta o
título/texto e dispara este workflow. Ele monta o card com o banner,
posta no Bluesky com o link clicável e confere se o link já não saiu.

Sem foto aproveitável, sai só texto. Nada aqui guarda senha em arquivo:
as senhas vivem só nos Secrets do GitHub e no cofre do NUTIN (o token).
