# LinuxQQ port

The upstream WhaleBridge injector targets `QQNT.dll`. LinuxQQ embeds the same
Node module loader inside its `qq` ELF, including the 129-byte comment slot used
by WhaleBridge, so the engine can be loaded by patching a copy of that binary.

Verified against LinuxQQ `3.2.30-50828` x64.

## 1. Prepare config

Copy `config.linux.example.json` to `config.json` and fill in:

- `qq_exe`: the **patched** executable created below.
- `qq_cwd`: directory containing `resources/app`.
- `self_uin`: the signed-in QQ number.
- `data_dir`: normally `$HOME/.config/QQ` on Linux.
- `port` and `ws_token`: the OneBot listener.

The engine also discovers Linux's `$XDG_CONFIG_HOME/QQ` automatically when
`data_dir` is omitted.

## 2. Patch a disposable QQ copy

```bash
python3 scripts/patch-linux.py \
  --source /path/to/QQ/qq \
  --dest /path/to/QQ/qq-wb \
  --boot "$PWD/src/linux/boot.js"
```

The original signed executable and app resources are not modified.

## 3. Start LinuxQQ with WhaleBridge

```bash
WB_QQ_BIN=/path/to/QQ/qq-wb ./scripts/start-linux.sh
```

The launcher uses Xvfb and a private D-Bus session. Check:

```bash
curl http://127.0.0.1:3902/health
```

## Linux-specific implementation notes

- LinuxQQ renderer calls require RFC 4122 callback IDs.
- `sendMsg` must receive `[body, null]`; `msgAttributeInfos` must be a real
  `Map` inside the renderer.
- The destination conversation must be focused before sending.
- Image cache names are lowercase MD5 on Linux.
- Reaction, nudge, and recall calls through the renderer `ntApi` return
  `promiseStatue: fail`. The engine uses the authenticated
  `NodeIQQNTWrapperSession` message service for those side effects instead.
- The engine emits OneBot `notify/poke` notices from QQ gray tips and
  `group_msg_emoji_like` notices from `onMsgInfoListUpdate`.
- Outgoing `reply` segments are built as QQ `elementType: 7 / replyElement`.
  Historically WhaleBridge only parsed incoming replies; Linux now sends real
  quoted replies as well.

## Remaining unsupported areas

File upload, voice/video sending, and merged-forward retrieval still depend on
kernel APIs that are not safely callable through this bridge.
