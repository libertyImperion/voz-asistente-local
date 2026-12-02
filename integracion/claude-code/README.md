# Integración con Claude Code

Este hook hace que Claude Code lea en voz alta un resumen de cada respuesta con tu voz local.

1. Instala la voz (`./instalar.sh` en la raíz del proyecto).
2. Copia el hook y dale permisos:
   ```bash
   mkdir -p ~/.claude/hooks && cp hablar-respuesta.sh ~/.claude/hooks/ && chmod +x ~/.claude/hooks/hablar-respuesta.sh
   ```
3. Añádelo a `~/.claude/settings.json`:
   ```json
   {
     "hooks": {
       "Stop": [
         { "hooks": [ { "type": "command", "command": "~/.claude/hooks/hablar-respuesta.sh" } ] }
       ]
     }
   }
   ```
4. Enciende o apaga la voz cuando quieras:
   ```bash
   touch ~/.claude/voz-activada   # habla
   rm ~/.claude/voz-activada      # calla
   ```

**Detalles:**
- Solo lee unos 600 caracteres limpios de markdown, y la pregunta final si la hay. Los detalles se leen en pantalla.
- Cada respuesta nueva corta la anterior.
- `pkill -x say` también la corta. Sirve, por ejemplo, para un atajo de teclado de «callar».
- Si el servicio falla, habla la voz del sistema. Puedes elegir cuál con `VOZ_RESPALDO_VOZ`, por ejemplo `Mónica`.
