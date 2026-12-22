# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-tts-plugin-wyoming/main/icon.png' card_color='#00897B' width='50' height='50' style='vertical-align:bottom'/> ovos-tts-plugin-wyoming

A voice for OpenVoiceOS from any
[Wyoming](https://github.com/OHF-Voice/wyoming) server – such as the **Piper**
app in Home Assistant. If it runs there already, OpenVoiceOS doesn't need a
model of its own.

> **Alpha** – new, and tried with Home Assistant's own Piper.

```
pip install --pre ovos-tts-plugin-wyoming
```

```json
"tts": {
  "module": "ovos-tts-plugin-wyoming",
  "ovos-tts-plugin-wyoming": {"host": "192.168.1.10", "port": 10200, "voice": "da_DK-talesyntese-medium"}
}
```

| | |
|---|---|
| `host`, `port` | where the server is. Piper is usually on 10200 |
| `voice` | one of the server's voices. Without it: the server's first for the language |
| `timeout` | seconds to wait for an answer (30) |

**Home Assistant's own app** keeps its port closed to the network. Open it under
the app's *Configuration → Network*. Another app in the same Home Assistant
reaches it as it is, at `core-piper`.

Speech recognition is a plugin of its own:
[ovos-stt-plugin-wyoming](https://github.com/emkay-voice/ovos-stt-plugin-wyoming).
For the other way – OpenVoiceOS' speech in Home Assistant – see
[wyoming-ovos-tts](https://github.com/OpenVoiceOS/wyoming-ovos-tts).

Made for [Emkay Home](https://github.com/emkay-voice/emkay-home), and works on any OVOS.

## Questions and ideas

Ask, share an idea or show what you made in [Smart home](https://github.com/orgs/emkay-voice/discussions/categories/smart-home) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-tts-plugin-wyoming/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
