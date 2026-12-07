# Setup (ek dafa) — Claude ye checks khud chalaye

```bash
python3 --version                    # 3.9+
ffmpeg -hide_banner -filters | grep -E " ass "      # 'ass' filter hona chahiye (libass)
yt-dlp --version
python3 -c "import faster_whisper, numpy, PIL; print('ok')"
edge-tts --version                   # 7.3 ya naya
```

Jo missing ho:

**Mac**
```bash
brew install ffmpeg yt-dlp
pip3 install -U faster-whisper edge-tts pillow numpy
```
**Windows** (PowerShell)
```bash
winget install Gyan.FFmpeg
winget install yt-dlp.yt-dlp
pip install -U faster-whisper edge-tts pillow numpy
```

Notes
- edge-tts purana ho to voice HTTP 403 deta hai → `pip3 install -U edge-tts`.
- Pehli transcription par whisper model (~500MB) download hota hai.
- Mac pe render hardware encoder (videotoolbox) se fast hai; Windows/Linux pe libx264.
- Fonts: Arial Black + Impact (Mac/Windows dono mein hote hain).
- YouTube "Sign in to confirm you're not a bot" / 429 de to thori der baad, ya `yt-dlp --cookies-from-browser chrome`.

## Optional: behtar awaaz — ai33.pro (ElevenLabs voices, sasti)
Default narrator **edge (Brian Multilingual) FREE** hai — kuch karne ki zaroorat nahi. Behtar/ElevenLabs awaaz chahiye to:
1. **https://ai33.pro** pe sign up → credits lo (paid, credit-based; ElevenLabs direct se sasta).
2. Dashboard → **API keys** → key copy.
3. **Voice ID** chuno — koi bhi ElevenLabs voice:
   - Seedha ye chalao: Brian (deep narrator) = `elevenlabs_nPczCjzI2devNBz1zQrb`
   - Ya apni pasand: **elevenlabs.io/app/voice-library** (free account) → voice sun ke pasand karo → **ID** copy →
     aage `elevenlabs_` lagao (sirf ID bhi chalegi, tool khud laga deta hai).
4. `studio/config.env` mein (na ho to `config.env.example` copy karke `config.env` banao):
   ```
   VOICE_PROVIDER=ai33
   AI33_KEY=apni-key
   AI33_VOICE=elevenlabs_nPczCjzI2devNBz1zQrb
   ```
5. Test: `python3 tools/voice.py --test ai33 "Testing one two three"` → `ok -> ...voice_test.mp3`.
   "key rejected" = key ghalat · "task failed" = voice id ghalat ya credits khatam.
Wapas free pe jaana ho to `VOICE_PROVIDER=edge`. Ek project ke liye sirf: `script.json` mein `"voice_provider": "ai33"`.

## Optional: script DeepSeek se likhwana
Default: **Claude Code khud script likhta hai** (kuch set nahi karna). DeepSeek se likhwani ho (sasti, Claude limits bachti hain):
1. Key lo: **openrouter.ai/keys** (aasan, $5 se bohat videos) ya **platform.deepseek.com** → API keys.
2. `studio/config.env`:
   ```
   SCRIPT_PROVIDER=openrouter        # ya deepseek, ya custom (+ SCRIPT_BASE_URL, SCRIPT_MODEL)
   SCRIPT_API_KEY=apni-key
   ```
3. Test: `python3 tools/write_script.py --test`. Phir Claude har video pe `write_script.py <project>` chalata hai aur
   result check karta hai. Wapas Claude pe: `SCRIPT_PROVIDER=claude`.
