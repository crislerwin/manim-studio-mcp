---
name: manim-architecture-videos
description: >-
  Padrão de produção de vídeos animados didáticos e explicativos com Manim Community
  (estilo 3Blue1Brown + Paleta Bronze Editorial) e narração sincronizada via Gemini TTS
  (`gemini-3.8-flash-lite-tts` / `GEMINI_API_KEY`). Use para criar, ajustar ou revisar
  roteiros, cenas Manim (`Scene`), diagramas, fluxos conceituais ou vídeos sobre qualquer
  tema ou ideia (arquitetura de software, tecnologia, negócios, finanças, educação) em
  16:9 (YouTube/Docs) ou 9:16 (Reels/Shorts), com ou sem repositório de código.
---

# Padrão de Vídeos de Arquitetura — Manim 3B1B + Bronze Editorial

Esta skill define a identidade visual, gramática de animação e pipeline de renderização para todos os vídeos técnicos produzidos na máquina (por **Mentor / `tech-educator`** ou qualquer sessão do Antigravity).

---

## 1. Ambiente & Kit Reutilizável

- **MCP Server (`manim-studio`):** quando o MCP `manim-studio` (`/Users/crisler/Documents/projects/manim-studio-mcp`) estiver ativo na sessão, preferir suas tools tipadas (`video_get_design_system`, `video_save_script`, `video_save_scene`, `video_render_preview`, `video_render_final`, `video_list_projects`, `video_open`) em vez de montar comandos manuais de shell.
- **Virtualenv Manim:** `~/OpenBot/Shared/videos/.venv/bin/manim` (Manim Community + FFmpeg).
- **Kit Visual & Áudio:** `~/OpenBot/Shared/videos/_template/`
  - `style_3b1b.py` — paleta Bronze Editorial, `NarratedArchScene(MovingCameraScene)`, primitivas portadas de `3b1b/videos` (**`GlowDot`**, **`FlashAround`**, **`VHighlight`**, **`attach_trail`** via `TracedPath`, **`state_cell`** com `ValueTracker`/`live_number`), ícones vetoriais (**`db_icon`**, **`queue_icon`**, **`lock_icon`**, **`clock_icon`**), `arch_node`, `flow_arrow`, `data_packet`, `zoom_to`, `zoom_reset`, `pan_to`, `focus_on`, `restore_focus`, `pulse_path`.
  - `geometry_kit.py` — âncoras na razão áurea **`φ`** (`phi_anchor`, `safe_bounds`), construtores exatos (`regular_ngon`, `golden_rectangle`, `log_spiral`, `platonic_mesh`, `timeline_track`) e asserções pré-render (**`assert_in_safe_bounds`**, **`assert_no_overlap`**, **`assert_euler`**).
  - `design_system.py` — Design System matemático 3B1B sobre `style_3b1b.py` + `geometry_kit.py`: zonas fixas (`HEADER`, `FOOTER`, `STAGE`, `LEFT_HALF`, `RIGHT_HALF`, `LEFT_GOLDEN`, `RIGHT_GOLDEN` + `place_in_zone`), escala tipográfica (`TYPE_H1..TYPE_SUPER`, `section_header`, `footer_super`), containers paramétricos (**`ProbBarGroup`**, **`token_strip`**, **`layer_stack`** com arco externo automático, **`causal_matrix`**, **`tradeoff_pair`**, **`cta_banner`**), gramática de transições (`transition_beat`, `reveal_staggered`, `connect_arc`, `highlight_beat`) e guardrails (`assert_inside_zone`, `assert_min_font_size`).
  - `gemini_tts.py` — cliente unificado de TTS com cache SHA-256 em `audio_cache/`: padrão **`TTS_PROVIDER=gemini`** usando **`gemini-3.8-flash-lite-tts`** (`Charon` como voz masculina PT-BR padrão, via `GEMINI_API_KEY`), com suporte opcional a `gemini-3.8-flash-tts` e motores locais (`qwen3`, `chatterbox`, `kokoro`).
- **Diretório de saída:** sempre criar cada vídeo em `~/OpenBot/Shared/videos/<slug>/` (nunca poluir repositórios de código de produção).

---

## 2. Identidade Visual — Paleta Bronze Editorial

Sempre importar as constantes de `style_3b1b.py` (nunca inventar cores aleatórias):

| Token | Hex | Uso Semântico |
| :--- | :--- | :--- |
| `BG_OBSIDIAN` / `GRID_LINE` | `#0B0A09` / `#2A211B` | Fundo profundo + `NumberPlane` sutil (`stroke_opacity=0.28`) |
| `SURFACE_CARD` / `SURFACE_BORDER` | `#171412` / `#3A2E25` | Preenchimento e borda base dos cards |
| `BRONZE_PRIMARY` | `#CD7F32` | Serviços principais, workers e assinatura da marca |
| `BRONZE_LIGHT` | `#E6A86E` | Títulos, setas ativas e bordas iluminadas |
| `GOLD_WARM` | `#F3C677` | Eventos de domínio, pacotes (`data_packet`) e `ShowPassingFlash` |
| `COPPER_DEEP` | `#A05A2C` | Camadas base, infraestrutura e armazenamento |
| `SAGE_SUCCESS` | `#7FB685` | Transações confirmadas (ACID), sucesso, consistência |
| `TERRACOTTA_ERR` | `#E06D53` | Erros, falhas, timeouts e compensações de Saga |
| `SLATE_INFO` | `#7AA2C4` | Clientes externos, gateways e ingress |
| `TEXT_PRIMARY` / `TEXT_MUTED` | `#F5EFE6` / `#A69888` | Títulos/labels em marfim quente e subtítulos em pedra quente |

---

## 3. Gramática de Animação (Estilo 3Blue1Brown)

1. **Pouco texto na tela (quem explica é a voz):**
   - Máximo de **2 a 4 palavras** por título de card e subtítulo curto (≤ 5 palavras).
   - Evitar parágrafos na tela; usar a narração para explicar o raciocínio enquanto a tela mostra o fluxo visual.
2. **Câmera Viva (`MovingCameraScene`):**
   - Nunca espremer 6+ componentes minúsculos no mesmo enquadramento estático.
   - Usar `self.zoom_to(mobject, scale=0.62)` ao detalhar um serviço ou transação, e `self.zoom_reset()` para retomar a visão sistêmica.
3. **Guiar o Olhar & Abrir a Mecânica por Dentro (receita `3b1b/videos`):**
   - **Nunca deixar tudo em caixas opacas:** quando explicar banco, ledger ou estado, abra o objeto com **`state_cell()` + `ValueTracker`/`DecimalNumber`** para animar valores mudando continuamente.
   - Usar `self.focus_on(ativos, todos)` (esmaecendo o resto para `opacity=0.22`) quando explicar um trecho específico.
   - Usar **`GlowDot` + `attach_trail()`** (`TracedPath` com dissipação) + `MoveAlongPath` e `self.pulse_path(seta, color=GOLD_WARM)` para mostrar eventos/requisições trafegando com rastro luminoso.
   - Usar **`FlashAround(alvo, color=GOLD_WARM)`**, **`VHighlight(alvo)`** e **`TransformMatchingShapes`** em expressões/filtros no instante em que a narração cita aquela transformação.
   - Usar **`self.pan_to(...)`** para deslizar a câmera entre atos mantendo o contexto anterior visível, evitando `FadeOut(tudo)` secos.
   - Usar os ícones vetoriais (`db_icon`, `queue_icon`, `lock_icon`, `clock_icon`) dentro de `arch_node(..., icon=...)`.
4. **Continuidade Orgânica & Ritmo (Sem Tela Parada no Título):**
   - **Nunca usar `Write(...)` em títulos ou textos de UI** (desenhar letra por letra em fonte sans-serif é lento e distrai). Use **`FadeIn(title, shift=UP*0.15)`** rápido (`0.6–0.8s`). Reserve `Write` apenas para fórmulas matemáticas/LaTeX curtas.
   - **Nunca deixar a tela parada só no título durante uma narração longa:** use **`with self.voiceover(texto):`** para subir o título ao topo e já construir o diagrama/fluxo **enquanto** a voz está explicando o problema.
   - Preferir `LaggedStart(..., lag_ratio=0.18)` e `ReplacementTransform` em vez de `FadeOut`/`FadeIn` secos.
   - Manter `rate_func=smooth` e margens seguras (`buff >= 0.4` das bordas; nunca sobrepor texto em setas).

---

## 4. Formatos de Tela & Duração Padrão

- **16:9 Explicativo (YouTube / Documentação — padrão):** `manim -pql` (480p15 preview) e `manim -pqh` (1080p60 final).
  - **Duração alvo:** **`3 a 5 minutos`** (`8 a 12 blocos` de 20–35s, ~450–750 palavras), com tempo para analogia concreta, mecânica aberta por dentro, quebra proposital e trade-offs reais.
  - **Deep Dive (quando solicitado):** **`6 a 10 minutos`** para temas densos ou múltiplos mecanismos integrados.
- **9:16 (Reels / Shorts / TikTok):** `45s – 75s` (~130–180 palavras), direto ao ponto. Adicionar no topo da cena:
  ```python
  from manim import config
  config.pixel_width = 1080
  config.pixel_height = 1920
  config.frame_width = 9.0
  config.frame_height = 16.0
  ```
  e organizar os nós em fluxo **vertical (`UP -> DOWN`)** em vez de horizontal.

---

## 5. Disciplina de Áudio, Didática Feynman & Roteiro de Alta Retenção

1. **Didática Estilo Richard Feynman (Obrigatório no Roteiro):**
   - **Intuição antes do jargão:** nunca comece despejando siglas ou definições de livro. Comece por uma situação concreta, física ou do cotidiano que torne o problema óbvio.
   - **Linguagem clara e direta:** se não dá para explicar simples, ainda não ficou claro. Use frases curtas, tom conversacional curioso e só introduza o termo técnico (ex: *OCC*, *Idempotência*, *Offset*) **depois** que a ideia visual já fez sentido.
   - **Construção incremental & honestidade nos limites:** mostre primeiro o caso simples funcionando, depois quebre ele propositalmente na tela para revelar por que o mecanismo existe e qual é o seu limite/trade-off real.
2. **Arquitetura de Alta Retenção (No Roteiro `script.md`):**
   - **Gancho imediato (0–5s, sem intro genérica):** confirmar o tema nos primeiros segundos com uma quebra de crença ou problema real, abrindo uma lacuna de curiosidade (*Information Gap*). Nunca começar com *"Olá pessoal, hoje vamos falar sobre..."*.
   - **Regra do "Mas / Portanto" (Causalidade):** validar que cada cena nasce da anterior por conflito (**"mas"**) ou consequência (**"portanto"**); eliminar transições fracas do tipo *"e depois"*.
   - **Escrita Inversa + Setup → Tension → Payoff (STP):** definir primeiro o *payoff* visual de cada cena, depois a tensão e só então a abertura. Entregar mini-recompensas visuais ao longo do vídeo sem abrir ciclos demais ao mesmo tempo.
   - **Escrita para o Ouvido + Formato 2 Colunas (AV Script):** no `script.md`, separar **Áudio (VO)** e **Visual (Manim / SUPER)** para que a imagem *prove* ou *complete* a fala em vez de repeti-la. Usar frases curtas (≤ 10–15 palavras), voz ativa e ~130–150 palavras/min.
   - **Fecho direto + Call to Action (CTA) enxuto:** após entregar o último *payoff* / *trade-off*, evitar resumos longos (*"em resumo..."*, *"para concluir..."*). Incluir um **CTA curto e natural** (curtir o vídeo, comentar o que achou ou sugerir o próximo tema, e se inscrever no canal) com card/texto discreto na tela, encerrando logo em seguida sem arrastar.
3. **Roteiro & Storyboard (HITL Gate):** escrever `script.md` em 2 colunas seguindo a duração do formato (para 16:9 padrão: **8 a 12 blocos de 20–35s**, somando **3–5 min**: *Gancho → Intuição/Analogia → Mecânica Aberta por Dentro → Quebra Proposital → Solução Completa & Trade-offs → CTA*) e pedir aprovação do usuário antes de sintetizar o áudio completo.
4. **Cache de Áudio Imutável:** ao iterar no design/layout/cores/animações, **manter as strings de texto dentro de `self.narrate(...)` / `with self.voiceover(...)` idênticas** para reaproveitar 100% os `.wav` em `audio_cache/` (custo zero de API).
5. **Preview Primeiro + Inspeção Visual de Frames (Obrigatório):**
   - Renderizar em `-pql` (480p), extrair 4–5 frames-chave com `ffmpeg` (ex: `ffmpeg -y -i preview.mp4 -vf "fps=1/12" frame_%02d.png`) e **inspecionar os PNGs visualmente** para garantir zero sobreposição de texto, zero números fora do card e boa composição antes de renderizar `-pqh` (1080p60).
   - **Estética 3B1B limpa:** evitar excesso de caixinhas/pílulas com borda para cada label; usar tipografia limpa flutuante, linhas divisórias sutis (`Line`), `Brace` e linhas do tempo (`NumberLine`) quando representar concorrência ou sequência temporal.
6. **Entrega:** informar o caminho do `.mp4` gerado e oferecer (ou rodar, quando pedido) `open <caminho-do-mp4>` para abrir no QuickTime.

---

## 6. Guardrails Anti-Bug (Lições Reais — Obrigatório)

1. **Zero dependência de LaTeX & Sem APIs Legadas (Manim CE v0.22.1):**
   - **Proibido** usar nomes de ManimGL (`ShowCreation`, `TextMobject`, `TexText`, `VFadeIn`) — usar exclusivamente APIs do **Manim Community v0.22.1** (`Create`, `Text`, `FadeIn`).
   - Não usar `MathTex`, `Tex` nem `DecimalNumber` padrão (chamam `latex` e quebram sem TeX). Para contadores numéricos animados, usar `live_number()` dentro de `state_cell()` (que ancora o updater automaticamente ao retângulo da célula).
   - Evitar cadeias de `Transform` no mesmo objeto (mutam pontos e distorcem proporções); preferir `ReplacementTransform` ou `ValueTracker`.
2. **Asserções Geométricas & Design System Pré-Render (`geometry_kit.py` + `design_system.py`):**
   - **Nunca chutar coordenadas arbitrárias** quando uma zona do `design_system.py` resolver (`place_in_zone(..., "LEFT_GOLDEN" | "RIGHT_GOLDEN" | "LEFT_HALF" | "RIGHT_HALF" | "STAGE")`, `section_header`, `footer_super`).
   - Sempre manter todos os elementos dentro do safe frame (`0.6u` de margem via `assert_in_safe_bounds`), verificar `assert_no_overlap` entre elementos estáticos e `assert_min_font_size` (`>= 14pt`) antes do render final.
   - Em cenas 3D (`ThreeDScene`), usar `platonic_mesh` (com `assert_euler`) e normais consistentes para evitar z-fighting.
   - Limitar iterações de ajuste visual a no máximo **3 tentativas** por cena após inspeção de frames em `-ql`.
3. **Desabilitar cache parcial do Manim (`disable_caching = True`):** o cache de segmentos parciais do Manim pode descartar silenciosamente trechos de `add_sound()` após renders interrompidos. Manter `manim_config.disable_caching = True` em `NarratedArchScene.setup()` (ou passar `--disable_caching`).
4. **Gemini 3.8 TTS (`speechMetadata.style` + `RIFF`):**
   - Nunca concatenar instruções de estilo dentro de `parts[].text` (o modelo 3.8 lê o campo literalmente em voz alta). Passar o estilo em `speechMetadata.style`.
   - Sempre checar `audio_bytes.startswith(b"RIFF")` / `mimeType` antes de escrever cabeçalho WAV — o Gemini 3.8 já retorna `audio/wav` completo com metadados no fim, e re-empacotar como PCM gera chiado alto nas pausas.
5. **Identidade vocal consistente:** se usar `voice` em `NarratedArchScene`, deixar `None` (para usar `Charon` do `gemini_tts.py`) ou fixar explicitamente a mesma voz em todas as cenas; nunca usar `VoiceDesign` sem âncora se precisar de timbre idêntico entre falas.
6. **Verificação automática de áudio pós-render:** antes de entregar o `.mp4` final em `1080p60`, rodar:
   ```bash
   /opt/homebrew/bin/ffmpeg -i <video.mp4> -af "silencedetect=noise=-45dB:d=2.0" -f null -
   ```
   para garantir que nenhuma cena ficou muda.
