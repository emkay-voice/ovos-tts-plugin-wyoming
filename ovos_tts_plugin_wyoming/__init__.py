"""ovos-tts-plugin-wyoming: a Wyoming server speaks, such as Home Assistant's Piper."""
import wave

from ovos_plugin_manager.templates.tts import TTS
from ovos_utils import classproperty
from ovos_utils.log import LOG

from .client import Wyoming, WyomingError, describe, for_language, voices


class WyomingTTS(TTS):
    """"tts": {"module": "ovos-tts-plugin-wyoming", "ovos-tts-plugin-wyoming": {"host": …, "port": 10200}}

    voice: one of the server's (da_DK-talesyntese-medium). Without one, its first for the language.
    timeout: seconds to wait for each piece of the sound.
    """

    def __init__(self, config=None):
        super().__init__(config=config, audio_ext="wav")
        self.host = self.config.get("host") or "127.0.0.1"
        self.port = int(self.config.get("port") or 10200)
        self.timeout = float(self.config.get("timeout") or 30)
        self._first = {}

    def voice_for(self, lang: str) -> str | None:
        """The server's first voice for a language; None leaves it to the server."""
        if lang not in self._first:
            try:
                fit = for_language(voices(describe(self.host, self.port)), lang)
            except WyomingError as e:
                LOG.warning(f"the voices could not be asked for: {e}")
                return None
            self._first[lang] = fit[0]["name"] if fit else None
        return self._first[lang]

    def get_tts(self, sentence, wav_file, lang=None, voice=None):
        lang = lang or self.lang
        # the voice in the configuration is for its language; another language gets one that speaks it
        own = self.config.get("voice") if lang.lower() == self.lang.lower() else None
        name = voice if voice and voice != "default" else own or self.voice_for(lang)
        with Wyoming(self.host, self.port, self.timeout) as w:
            w.send("synthesize", {"text": sentence, **({"voice": {"name": name}} if name else {})})
            out = None
            try:
                for kind, data, pcm in w.events("audio-stop"):
                    if kind == "audio-start":
                        out = wave.open(str(wav_file), "wb")
                        out.setframerate(data["rate"])
                        out.setsampwidth(data["width"])
                        out.setnchannels(data["channels"])
                    elif kind == "audio-chunk" and out:
                        out.writeframes(pcm)
            finally:
                if out:
                    out.close()
        if out is None:
            raise WyomingError("the Wyoming server said nothing")
        return str(wav_file), None

    @classproperty
    def available_languages(cls) -> set:
        # the server's to say, and it isn't known before there is one
        return set()
