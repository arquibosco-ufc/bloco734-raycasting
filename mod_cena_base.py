# mod_cena_base.py

def get_html_cena_base(modo_noite: bool = False, ativar_sol: bool = True, ativar_spots: bool = True) -> str:
    template = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<title>Bloco 734 — Campus CT 3D Interativo</title>
<style>
  /* ... TODO o CSS base que estava no template do app.py ... */
</style>
__CSS_EXTRA__
</head>
<body>
  <!-- ... TODO o HTML do #game-wrapper, modais e HUD que estava no template ... -->

<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script>
(function() {
  const MODO_NOITE = __MODO_NOITE__;
  let sunEnabled = __ATIVAR_SOL__;
  let spotsEnabled = __ATIVAR_SPOTS__;

  // ... TODO o JavaScript do jogo (SoundEngine, Three.js, Bloco 734, Lab Asfalto, Creto, animate, window.CAMPUS) ...
})();
</script>
__SCRIPTS_MODULOS__
</body>
</html>"""

    return (
        template
        .replace("__MODO_NOITE__", "true" if modo_noite else "false")
        .replace("__ATIVAR_SOL__", "true" if ativar_sol else "false")
        .replace("__ATIVAR_SPOTS__", "true" if ativar_spots else "false")
    )
