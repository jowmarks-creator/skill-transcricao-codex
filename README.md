# transcribe-whatsapp-audio

Skill para Codex transcrever audios de WhatsApp, especialmente `.opus` / Ogg Opus, usando `ffmpeg` e `whisper-cli` localmente.

Este repositorio deve ser publicado sem modelos Whisper. O modelo recomendado (`medium`) deve ser baixado na maquina do usuario, em uma pasta persistente.

## O que entra no repositorio

- `SKILL.md`: instrucoes que o Codex le quando a skill e acionada.
- `scripts/transcribe_audio.py`: script local de conversao e transcricao.
- `README.md`: instrucoes de instalacao para humanos e para o Codex do cliente.

## Instalacao no Codex do cliente

Depois que este repositorio estiver no GitHub, clone diretamente para a pasta global de skills do Codex:

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
git clone <URL_DO_REPOSITORIO> "${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio"
```

Se a pasta ja existir, atualize com:

```bash
git -C "${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio" pull
```

Depois de clonar ou atualizar, reinicie o Codex se a skill nao aparecer automaticamente.

## Dependencias locais

Para transcrever audio, a maquina precisa ter:

- `python3`
- `ffmpeg`
- `whisper-cli` do projeto `whisper.cpp`
- `curl` somente para baixar modelo

No macOS com Homebrew:

```bash
brew install ffmpeg whisper-cpp
```

Para conferir:

```bash
python3 --version
ffmpeg -version
whisper-cli --help
curl --version
```

## Modelo recomendado

Modelo padrao recomendado: `medium`.

Pasta persistente padrao:

```txt
~/.cache/aira-whisper-models/
```

Arquivo esperado:

```txt
~/.cache/aira-whisper-models/ggml-medium.bin
```

O modelo nao deve ser versionado no GitHub. Ele sera baixado diretamente da fonte usada pelo `whisper.cpp`.

Antes de baixar, o Codex deve pedir autorizacao explicita ao usuario, porque o comando acessa a rede e baixa um arquivo grande.

Comando para baixar/verificar o modelo `medium`:

```bash
SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio"
python3 "$SKILL_DIR/scripts/transcribe_audio.py" --model-size medium --download-model --install-model-only
```

Saida esperada quando tudo estiver pronto:

```txt
Model ready: <home>/.cache/aira-whisper-models/ggml-medium.bin
```

Tambem e possivel usar uma pasta de modelo propria:

```bash
SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio"
python3 "$SKILL_DIR/scripts/transcribe_audio.py" \
  --model-size medium \
  --model-dir "$HOME/.cache/aira-whisper-models" \
  --download-model \
  --install-model-only
```

## Uso

```bash
SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio"
python3 "$SKILL_DIR/scripts/transcribe_audio.py" "/caminho/para/audio.opus" --language pt
```

Se o modelo ainda nao existir, o script vai orientar a repetir com `--download-model`.

## Prompt sugerido para o cliente usar no Codex dele

```txt
Clone este repositorio em ${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio, leia o SKILL.md e integre a skill ao meu Codex. Depois, peca minha autorizacao antes de baixar o modelo medium recomendado. Quando eu autorizar, rode o comando de instalacao do modelo em ~/.cache/aira-whisper-models.
```

## Observacoes de seguranca

- Nao coloque arquivos `.bin` de modelo no repositorio.
- Nao coloque audios de clientes no repositorio.
- Trate transcricoes como rascunho quando houver nomes, termos tecnicos ou trechos incertos.
