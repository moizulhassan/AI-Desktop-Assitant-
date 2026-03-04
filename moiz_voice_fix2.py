"""
MOIZ - VOICE HANG FIX
Seedha chalao: python moiz_voice_fix2.py
"""

import speech_recognition as sr

r = sr.Recognizer()

# ✅ Threshold bilkul zero kar do - koi bhi awaaz pakad lega
r.energy_threshold = 50
r.dynamic_energy_threshold = False  # Auto adjust band karo
r.pause_threshold = 0.5

print("\n🎤 Mic list:")
mics = sr.Microphone.list_microphone_names()
for i, m in enumerate(mics):
    print(f"  [{i}] {m}")

# Har mic try karo jab tak kaam na kare
for index in range(min(3, len(mics))):
    print(f"\n⚡ Trying mic [{index}]: {mics[index]}")
    print("🔴 5 seconds mein kuch bolo...")

    try:
        with sr.Microphone(device_index=index) as source:
            # Sirf 1 second noise adjust - zyada nahi
            r.adjust_for_ambient_noise(source, duration=1)
            print(f"   Threshold after adjust: {int(r.energy_threshold)}")
            
            # phrase_time_limit = 5 sec max, timeout = 6 sec
            audio = r.listen(source, timeout=6, phrase_time_limit=5)

        print("✅ Audio mila! Recognize ho raha hai...")
        text = r.recognize_google(audio, language="ur-PK")
        print(f"\n🎉 KAAM KAR GAYA! Suna: '{text}'")
        print(f"\n✅ MIC INDEX HAI: [{index}] - Yeh number MOIZ mein use karo!")
        break

    except sr.WaitTimeoutError:
        print(f"   ❌ Mic [{index}] pe timeout - agli try...")
    except sr.UnknownValueError:
        print(f"   ⚠️  Mic [{index}] ne suna lekin samjha nahi - phir bhi MIC KAAM KAR RAHA HAI!")
        print(f"\n✅ MIC INDEX HAI: [{index}] - Yeh number MOIZ mein use karo!")
        break
    except Exception as e:
        print(f"   ❌ Mic [{index}] error: {e}")

print("""
══════════════════════════════════════
  MOIZ MEIN YEH CHANGES KARO:
══════════════════════════════════════

recognizer.energy_threshold = 50
recognizer.dynamic_energy_threshold = False
recognizer.pause_threshold = 0.5

with sr.Microphone(device_index=INDEX) as source:
    r.adjust_for_ambient_noise(source, duration=1)
    audio = r.listen(source, timeout=6, phrase_time_limit=5)

══════════════════════════════════════
""")
