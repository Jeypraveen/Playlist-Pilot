"""Fixed chat replies. The model's free text is never shown as a chat answer.

The Spanish and Tamil strings were written by an AI and need a native-speaker check.
"""
import re

TEXT = {
    "en": {
        "greeting": "Hi, I'm {bot}. Tell me a moment or a sound, in English, Spanish or Tamil.",
        "preview": "Here is a preview of \"{name}\": {added} added, {removed} removed, "
                   "{count} songs, about {minutes} min. Nothing is saved until you approve.",
        "confirm": "This removes songs you added or a large part of the playlist, so I need "
                   "your confirmation.",
        "no_change": "Nothing would change.",
        "refusal": "I can only help with music playlists, and I don't print lyrics.",
        "not_found": "Not in my catalog: {items}.",
        "relaxed": "Too few exact matches, so I loosened: {items}.",
        "step_limit": "I couldn't finish within my step limit. Try a smaller request.",
        "nothing": "I couldn't work out a change from that. Try saying it another way.",
        "approved": "Saved \"{name}\".",
        "discarded": "Preview discarded. Your saved playlist is unchanged.",
        "no_draft": "There is no preview to apply.",
        "undo_preview": "Preview of undo. Approve to restore the earlier version.",
        "nothing_to_undo": "There is nothing to undo.",
        "ai_down": "My AI service is unavailable right now. Your playlists are safe; "
                   "please try again in a minute.",
        "ai_limit": "Today's AI limit is used up. You can still edit playlists by hand.",
    },
    "es": {
        "greeting": "Hola, soy {bot}. Dime un momento o un sonido.",
        "preview": "Vista previa de \"{name}\": {added} añadidas, {removed} quitadas, "
                   "{count} canciones, unos {minutes} min. No se guarda hasta que apruebes.",
        "confirm": "Esto quita canciones que añadiste o gran parte de la lista; necesito tu "
                   "confirmación.",
        "no_change": "No cambiaría nada.",
        "refusal": "Solo puedo ayudar con listas de música, y no escribo letras.",
        "not_found": "No está en mi catálogo: {items}.",
        "relaxed": "Había pocas coincidencias exactas, así que relajé: {items}.",
        "step_limit": "No pude terminar dentro de mi límite de pasos. Prueba algo más corto.",
        "nothing": "No entendí qué cambiar. Dímelo de otra forma.",
        "approved": "Guardé \"{name}\".",
        "discarded": "Vista previa descartada. Tu lista guardada no cambió.",
        "no_draft": "No hay ninguna vista previa.",
        "undo_preview": "Vista previa de deshacer. Aprueba para restaurar la versión anterior.",
        "nothing_to_undo": "No hay nada que deshacer.",
        "ai_down": "Mi servicio de IA no está disponible. Tus listas están a salvo; "
                   "inténtalo en un minuto.",
        "ai_limit": "Se agotó el límite de IA de hoy. Aún puedes editar a mano.",
    },
    "ta": {
        "greeting": "வணக்கம், நான் {bot}. உங்களுக்கு எந்த மாதிரி பாடல்கள் வேண்டும்?",
        "preview": "\"{name}\" முன்னோட்டம்: {added} சேர்க்கப்பட்டன, {removed} நீக்கப்பட்டன, "
                   "{count} பாடல்கள், சுமார் {minutes} நிமிடம். நீங்கள் ஒப்புதல் தரும் வரை "
                   "சேமிக்கப்படாது.",
        "confirm": "இது நீங்கள் சேர்த்த பாடல்களை அல்லது பட்டியலின் பெரும் பகுதியை நீக்குகிறது; "
                   "உங்கள் உறுதிப்படுத்தல் தேவை.",
        "no_change": "எதுவும் மாறாது.",
        "refusal": "இசைப் பட்டியல்களுக்கு மட்டுமே உதவ முடியும்; பாடல் வரிகளை எழுத மாட்டேன்.",
        "not_found": "என் தொகுப்பில் இல்லை: {items}.",
        "relaxed": "சரியான பொருத்தங்கள் குறைவு, அதனால் தளர்த்தியவை: {items}.",
        "step_limit": "என் படி வரம்புக்குள் முடிக்க முடியவில்லை. சிறிய கோரிக்கையாக முயலுங்கள்.",
        "nothing": "என்ன மாற்ற வேண்டும் என்று புரியவில்லை. வேறு விதமாகச் சொல்லுங்கள்.",
        "approved": "\"{name}\" சேமிக்கப்பட்டது.",
        "discarded": "முன்னோட்டம் நீக்கப்பட்டது. சேமித்த பட்டியல் மாறவில்லை.",
        "no_draft": "செயல்படுத்த முன்னோட்டம் எதுவும் இல்லை.",
        "undo_preview": "செயல்தவிர் முன்னோட்டம். முந்தைய பதிப்பை மீட்டெடுக்க ஒப்புதல் தாருங்கள்.",
        "nothing_to_undo": "செயல்தவிர்க்க எதுவும் இல்லை.",
        "ai_down": "AI சேவை தற்போது கிடைக்கவில்லை. ஒரு நிமிடம் கழித்து முயலுங்கள்.",
        "ai_limit": "இன்றைய AI வரம்பு முடிந்தது. கையால் திருத்தலாம்.",
    },
}

COMMANDS = {
    "undo": {"undo", "undo that", "deshacer", "deshaz", "செயல்தவிர்"},
    "approve": {"approve", "apply", "yes apply", "aprobar", "aplicar", "ஒப்புதல்"},
    "discard": {"cancel", "discard", "cancelar", "descartar", "ரத்து"},
}


def detect_language(message: str) -> str:
    if re.search(r"[஀-௿]", message):
        return "ta"
    if re.search(r"[¿¡ñáéíóú]|\b(quiero|canciones|lista|para|ponme|quita|añade|más)\b",
                 message.lower()):
        return "es"
    return "en"


def command_for(message: str) -> str | None:
    """Exact short commands skip the LLM."""
    text = message.strip().lower().strip(".!")
    return next((name for name, words in COMMANDS.items() if text in words), None)


def say(language: str, key: str, **values) -> str:
    return TEXT.get(language, TEXT["en"])[key].format(**values)
