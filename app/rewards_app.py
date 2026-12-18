#!/usr/bin/env python3
"""MHTri rewards: the odds of every quest reward, and what you actually got the moment the game rolls it, read
live from Dolphin.

Method (no cheats): make a save state when "Quest complete" appears and let the quest end; the app reads the
rewards the moment the game rolls them (before the result screen) and tells you whether your item came out.
If not, load the state, do something different during the countdown (any action changes the roll) and retry.
The calculation is in rewards_core.py, shared with the command-line version.
"""
import tkinter as tk
from tkinter import ttk

import rewards_core as rc
import ui_kit

TEXT = {
    'it': {
        'step_t': 'Cosa fare adesso',
        'step_n': 'Passo %d di 4',
        'chips': 'Missione|Obiettivo|Stato salvato|Estrazione',
        's1': 'Parti per una missione.',
        's2': 'Scegli l\'oggetto che ti serve: cliccalo nell\'elenco "Ricompense possibili" qui sotto.',
        's3': 'Completa la missione. Quando compare "Missione principale completata!", fai subito uno stato salvato (Maiusc+F1).',
        's4': "Se non l'hai ancora fatto, fai ora lo stato salvato (Maiusc+F1). Poi aspetta: le ricompense vengono estratte circa 2 secondi dopo la fine del conto alla rovescia (con Tab Dolphin va più veloce).",
        's_hit': "Fatto: l'oggetto è tuo.",
        's_miss': 'Non è uscito. Carica lo stato (F1) e durante il conto alla rovescia fai qualcosa di diverso (muoviti, attacca, usa un oggetto), poi aspetta di nuovo. Se carichi e non fai niente esce la stessa cosa.',
        's_none': "Ecco le ricompense. Per cercare un oggetto preciso, sceglilo nell'elenco e riprova da uno stato salvato.",
        's_failed': 'Missione non completata: nessuna ricompensa. Se avevi uno stato salvato, caricalo (F1).',
        'assumed': 'Probabilità se completi: %s',
        'legend': '"Esce" = probabilità di ottenerlo almeno una volta in questa missione.',
        'kv': '%s: %s',
        'need_live': 'Quest\'app funziona dal vivo: avvia Monster Hunter Tri in Dolphin e la lettura parte da sola.',
        'unsupported': 'Versione giapponese: non supportata (indirizzi diversi).',
        'idle_t': 'In attesa di una missione',
        'idle_b': 'Parti per una missione: qui compaiono le ricompense possibili con le probabilità e, alla fine '
                  'della missione, quelle che hai ottenuto.',
        'last': 'Ultima estrazione',
        'goals': 'Obiettivi', 'g_main': 'Missione principale', 'g_sa': 'Sotto-missione A', 'g_sb': 'Sotto-missione B',
        'done': 'completata', 'todo': 'non completata',
        'skills': 'Abilità', 'none': 'nessuna che conti per le ricompense',
        'odds': 'Ricompense possibili', 'click': 'Clicca un oggetto per sceglierlo come obiettivo (anche più di uno).',
        'col_item': 'Oggetto', 'col_any': 'Esce',
        'main': 'Principali', 'extra': 'Extra', 'sub_a': 'Sotto-missione A', 'sub_b': 'Sotto-missione B',
        'breaks': 'Rotture', 'capture': 'Cattura', 'other': 'Altro', 'others': 'Altri mostri',
        'target': 'Obiettivo: %s', 'target_p': 'Probabilità per tentativo: %.1f%%  ·  in media 1 tentativo su %.1f',
        'target_none': 'Nessun obiettivo scelto.',
        'target_never': 'Con gli obiettivi completati finora non esce mai.',
        'clear': 'Togli obiettivi',
        'arena': 'Arena: le probabilità valgono per un tempo da medaglia d\'oro (con l\'argento o senza medaglia '
                 'escono meno oggetti).',
        'wait_roll': 'In attesa dell\'estrazione: avviene circa 2 secondi dopo la fine del conto alla rovescia.',
        'failed': 'La missione non è stata completata: nessuna ricompensa.',
        'rolled': 'Estratto!', 'hit': 'PRESO: %s',
        'miss': 'Non c\'è. Carica lo stato e riprova facendo qualcosa di diverso durante il conto alla rovescia.',
        'attempts': 'Tentativi su questa missione: %d  ·  presi: %d',
        'notcounted': 'Rotture, catture e altri mostri non sono compresi nelle probabilità.',
        'how': 'Come si usa',
        'h1': 'Quando compare "Missione principale completata!", fai uno stato salvato (Maiusc+F1).',
        'h2': 'Per fare prima, togli il limite di velocità di Dolphin (tasto Tab, se non l\'hai cambiato).',
        'h3': 'L\'app legge le ricompense nel momento in cui il gioco le estrae, prima della schermata dei '
              'risultati, e ti dice se c\'è il tuo oggetto.',
        'h4': 'Se non c\'è, ricarica lo stato (F1) e durante il conto alla rovescia fai qualcosa di diverso: '
              'muoviti, attacca, usa un oggetto. Se ricarichi e non fai niente esce di nuovo la stessa cosa.',
        'h5': 'Nessun trucco e nessuna modifica al gioco: solo stati salvati.',
        'us_note_live': '',
    },
    'en': {
        'step_t': 'What to do now',
        'step_n': 'Step %d of 4',
        'chips': 'Quest|Target|Save state|Roll',
        's1': 'Depart on a quest.',
        's2': 'Choose the item you need: click it in the "Possible rewards" list below.',
        's3': 'Complete the quest. When "Main Quest complete!" appears, make a save state at once (Shift+F1).',
        's4': "If you haven't yet, make the save state now (Shift+F1). Then wait: the rewards are rolled about 2 seconds after the countdown ends (Tab makes Dolphin go faster).",
        's_hit': 'Done: the item is yours.',
        's_miss': "It didn't come out. Load the state (F1), do something different during the countdown (move, attack, use an item), then wait again. Loading and doing nothing gives the same result.",
        's_none': 'Here are the rewards. To go after a specific item, choose it in the list and retry from a save state.',
        's_failed': 'Quest not completed: no rewards. If you made a save state, load it (F1).',
        'assumed': 'Odds if you complete: %s',
        'legend': '"Comes out" = chance of getting it at least once in this quest.',
        'kv': '%s: %s',
        'need_live': 'This app works live: start Monster Hunter Tri in Dolphin and reading starts by itself.',
        'unsupported': 'Japanese version: not supported (different addresses).',
        'idle_t': 'Waiting for a quest',
        'idle_b': 'Depart on a quest: the possible rewards and their odds appear here and, when the quest ends, '
                  'the ones you got.',
        'last': 'Last roll',
        'goals': 'Goals', 'g_main': 'Main Quest', 'g_sa': 'Subquest A', 'g_sb': 'Subquest B',
        'done': 'complete', 'todo': 'not complete',
        'skills': 'Skills', 'none': 'none that affects rewards',
        'odds': 'Possible rewards', 'click': 'Click an item to make it your target (more than one is fine).',
        'col_item': 'Item', 'col_any': 'Comes out',
        'main': 'Main', 'extra': 'Extra', 'sub_a': 'Subquest A', 'sub_b': 'Subquest B',
        'breaks': 'Breaks', 'capture': 'Capture', 'other': 'Other', 'others': 'Other monsters',
        'target': 'Target: %s', 'target_p': 'Chance per attempt: %.1f%%  ·  1 attempt in %.1f on average',
        'target_none': 'No target chosen.',
        'target_never': 'With the goals completed so far it never comes out.',
        'clear': 'Clear targets',
        'arena': 'Arena: the odds are for a gold-medal time (with silver or no medal fewer items come out).',
        'wait_roll': 'Waiting for the roll: it happens about 2 seconds after the countdown ends.',
        'failed': 'The quest was not completed: no rewards.',
        'rolled': 'Rolled!', 'hit': 'GOT IT: %s',
        'miss': 'Not there. Load the state and try again, doing something different during the countdown.',
        'attempts': 'Attempts on this quest: %d  ·  hits: %d',
        'notcounted': 'Breaks, captures and other monsters are not included in the odds.',
        'how': 'How to use it',
        'h1': 'When "Main Quest complete!" appears, make a save state (Shift+F1).',
        'h2': 'To go faster, turn off Dolphin\'s speed limit (Tab key, unless you changed it).',
        'h3': 'The app reads the rewards the moment the game rolls them, before the result screen, and tells you '
              'whether your item is there.',
        'h4': 'If not, load the state (F1) and do something different during the countdown: move, attack, use an '
              'item. Loading and doing nothing gives the same result again.',
        'h5': 'No cheats, no changes to the game: only save states.',
        'us_note_live': '',
    },
    'fr': {
        'step_t': 'Que faire maintenant',
        'step_n': 'Étape %d sur 4',
        'chips': 'Quête|Cible|État sauvegardé|Tirage',
        's1': 'Partez en quête.',
        's2': "Choisissez l'objet qu'il vous faut : cliquez dessus dans la liste « Récompenses possibles » ci-dessous.",
        's3': 'Finissez la quête. Quand « Quête principale finie ! » apparaît, faites tout de suite un état sauvegardé (Maj+F1).',
        's4': "Si ce n'est pas fait, faites l'état sauvegardé maintenant (Maj+F1). Puis attendez : les récompenses sont tirées environ 2 secondes après la fin du compte à rebours (Tab accélère Dolphin).",
        's_hit': "C'est fait : l'objet est à vous.",
        's_miss': "Il n'est pas sorti. Chargez l'état (F1), faites autre chose pendant le compte à rebours (bougez, attaquez, utilisez un objet), puis attendez à nouveau. Charger sans rien faire redonne le même résultat.",
        's_none': 'Voici les récompenses. Pour viser un objet précis, choisissez-le dans la liste et réessayez depuis un état sauvegardé.',
        's_failed': 'Quête non finie : aucune récompense. Si vous aviez un état sauvegardé, chargez-le (F1).',
        'assumed': 'Chances si vous finissez : %s',
        'legend': "« Sort » = chance de l'obtenir au moins une fois dans cette quête.",
        'kv': '%s : %s',
        'need_live': 'Cette app fonctionne en direct : lancez Monster Hunter Tri dans Dolphin et la lecture démarre '
                     'toute seule.',
        'unsupported': 'Version japonaise : non prise en charge (adresses différentes).',
        'idle_t': 'En attente d\'une quête',
        'idle_b': 'Partez en quête : les récompenses possibles et leurs chances s\'affichent ici et, à la fin de la '
                  'quête, celles que vous avez obtenues.',
        'last': 'Dernier tirage',
        'goals': 'Objectifs', 'g_main': 'Quête principale', 'g_sa': 'Sous-quête A', 'g_sb': 'Sous-quête B',
        'done': 'finie', 'todo': 'pas finie',
        'skills': 'Talents', 'none': 'aucun qui compte pour les récompenses',
        'odds': 'Récompenses possibles',
        'click': 'Cliquez sur un objet pour en faire votre cible (plusieurs possibles).',
        'col_item': 'Objet', 'col_any': 'Sort',
        'main': 'Principales', 'extra': 'Bonus', 'sub_a': 'Sous-quête A', 'sub_b': 'Sous-quête B',
        'breaks': 'Destructions', 'capture': 'Capture', 'other': 'Autre', 'others': 'Autres monstres',
        'target': 'Cible : %s', 'target_p': 'Chance par essai : %.1f %%  ·  en moyenne 1 essai sur %.1f',
        'target_none': 'Aucune cible choisie.',
        'target_never': 'Avec les objectifs finis jusqu\'ici, il ne sort jamais.',
        'clear': 'Retirer les cibles',
        'arena': 'Arène : les chances valent pour un temps de médaille d\'or (avec l\'argent ou sans médaille, '
                 'moins d\'objets sortent).',
        'wait_roll': 'En attente du tirage : il a lieu environ 2 secondes après la fin du compte à rebours.',
        'failed': 'La quête n\'a pas été finie : aucune récompense.',
        'rolled': 'Tiré !', 'hit': 'OBTENU : %s',
        'miss': 'Absent. Chargez l\'état et réessayez en faisant autre chose pendant le compte à rebours.',
        'attempts': 'Essais sur cette quête : %d  ·  réussis : %d',
        'notcounted': 'Les destructions, captures et autres monstres ne sont pas compris dans les chances.',
        'how': 'Mode d\'emploi',
        'h1': 'Quand « Quête principale finie ! » apparaît, faites un état sauvegardé (Maj+F1).',
        'h2': 'Pour aller plus vite, désactivez la limite de vitesse de Dolphin (touche Tab, sauf si vous l\'avez '
              'changée).',
        'h3': 'L\'app lit les récompenses au moment où le jeu les tire, avant l\'écran des résultats, et vous dit si '
              'votre objet y est.',
        'h4': 'Sinon, rechargez l\'état (F1) et faites autre chose pendant le compte à rebours : bougez, attaquez, '
              'utilisez un objet. Recharger sans rien faire redonne le même résultat.',
        'h5': 'Aucune triche, aucune modification du jeu : seulement des états sauvegardés.',
        'us_note_live': '',
    },
    'es': {
        'step_t': 'Qué hacer ahora',
        'step_n': 'Paso %d de 4',
        'chips': 'Misión|Objetivo|Estado guardado|Sorteo',
        's1': 'Sal de misión.',
        's2': 'Elige el objeto que necesitas: haz clic en él en la lista «Recompensas posibles» de abajo.',
        's3': 'Completa la misión. Cuando aparezca «¡Misión principal completada!», haz enseguida un estado guardado (Mayús+F1).',
        's4': 'Si aún no lo has hecho, haz ahora el estado guardado (Mayús+F1). Luego espera: las recompensas se sortean unos 2 segundos después del final de la cuenta atrás (con Tab Dolphin va más rápido).',
        's_hit': 'Hecho: el objeto es tuyo.',
        's_miss': 'No ha salido. Carga el estado (F1), haz algo distinto durante la cuenta atrás (muévete, ataca, usa un objeto) y vuelve a esperar. Si cargas y no haces nada, sale lo mismo.',
        's_none': 'Aquí están las recompensas. Para buscar un objeto concreto, elígelo en la lista y reinténtalo desde un estado guardado.',
        's_failed': 'Misión no completada: sin recompensas. Si tenías un estado guardado, cárgalo (F1).',
        'assumed': 'Probabilidades si completas: %s',
        'legend': '«Sale» = probabilidad de conseguirlo al menos una vez en esta misión.',
        'kv': '%s: %s',
        'need_live': 'Esta app funciona en directo: inicia Monster Hunter Tri en Dolphin y la lectura empieza sola.',
        'unsupported': 'Versión japonesa: no compatible (direcciones distintas).',
        'idle_t': 'Esperando una misión',
        'idle_b': 'Sal de misión: aquí aparecen las recompensas posibles con sus probabilidades y, al terminar la '
                  'misión, las que has conseguido.',
        'last': 'Último sorteo',
        'goals': 'Objetivos', 'g_main': 'Misión principal', 'g_sa': 'Submisión A', 'g_sb': 'Submisión B',
        'done': 'completada', 'todo': 'no completada',
        'skills': 'Habilidades', 'none': 'ninguna que afecte a las recompensas',
        'odds': 'Recompensas posibles',
        'click': 'Haz clic en un objeto para elegirlo como objetivo (puedes elegir varios).',
        'col_item': 'Objeto', 'col_any': 'Sale',
        'main': 'Principales', 'extra': 'Extra', 'sub_a': 'Submisión A', 'sub_b': 'Submisión B',
        'breaks': 'Roturas', 'capture': 'Captura', 'other': 'Otros', 'others': 'Otros monstruos',
        'target': 'Objetivo: %s', 'target_p': 'Probabilidad por intento: %.1f %%  ·  de media 1 intento de cada %.1f',
        'target_none': 'Ningún objetivo elegido.',
        'target_never': 'Con los objetivos completados hasta ahora no sale nunca.',
        'clear': 'Quitar objetivos',
        'arena': 'Arena: las probabilidades valen para un tiempo de medalla de oro (con plata o sin medalla '
                 'salen menos objetos).',
        'wait_roll': 'Esperando el sorteo: ocurre unos 2 segundos después del final de la cuenta atrás.',
        'failed': 'La misión no se ha completado: sin recompensas.',
        'rolled': '¡Sorteado!', 'hit': 'CONSEGUIDO: %s',
        'miss': 'No está. Carga el estado y vuelve a intentarlo haciendo algo distinto durante la cuenta atrás.',
        'attempts': 'Intentos en esta misión: %d  ·  conseguidos: %d',
        'notcounted': 'Las roturas, capturas y otros monstruos no están incluidos en las probabilidades.',
        'how': 'Cómo se usa',
        'h1': 'Cuando aparezca «¡Misión principal completada!», haz un estado guardado (Mayús+F1).',
        'h2': 'Para ir más rápido, quita el límite de velocidad de Dolphin (tecla Tab, si no la has cambiado).',
        'h3': 'La app lee las recompensas en el momento en que el juego las sortea, antes de la pantalla de '
              'resultados, y te dice si está tu objeto.',
        'h4': 'Si no está, carga el estado (F1) y durante la cuenta atrás haz algo distinto: muévete, ataca, usa un '
              'objeto. Si cargas y no haces nada, vuelve a salir lo mismo.',
        'h5': 'Sin trucos ni cambios en el juego: solo estados guardados.',
        'us_note_live': '',
    },
    'de': {
        'step_t': 'Was jetzt zu tun ist',
        'step_n': 'Schritt %d von 4',
        'chips': 'Quest|Ziel|Speicherstatus|Ziehung',
        's1': 'Brich zu einer Quest auf.',
        's2': 'Wähle das Objekt, das du brauchst: Klicke es unten in der Liste „Mögliche Belohnungen“ an.',
        's3': 'Erfülle die Quest. Wenn „Hauptquest erfüllt!“ erscheint, erstelle sofort einen Speicherstatus (Umschalt+F1).',
        's4': 'Falls noch nicht geschehen, erstelle jetzt den Speicherstatus (Umschalt+F1). Dann warte: Die Belohnungen werden etwa 2 Sekunden nach dem Ende des Countdowns gezogen (mit Tab läuft Dolphin schneller).',
        's_hit': 'Geschafft: Das Objekt gehört dir.',
        's_miss': 'Es ist nicht gekommen. Lade den Status (F1), mach während des Countdowns etwas anderes (bewegen, angreifen, ein Objekt benutzen) und warte erneut. Lädst du und tust nichts, kommt dasselbe.',
        's_none': 'Hier sind die Belohnungen. Um ein bestimmtes Objekt zu bekommen, wähle es in der Liste und versuche es erneut ab einem Speicherstatus.',
        's_failed': 'Quest nicht erfüllt: keine Belohnungen. Wenn du einen Speicherstatus hattest, lade ihn (F1).',
        'assumed': 'Chancen, wenn du erfüllst: %s',
        'legend': '„Kommt“ = Chance, es in dieser Quest mindestens einmal zu bekommen.',
        'kv': '%s: %s',
        'need_live': 'Diese App arbeitet live: Starte Monster Hunter Tri in Dolphin, das Lesen beginnt von selbst.',
        'unsupported': 'Japanische Version: nicht unterstützt (andere Adressen).',
        'idle_t': 'Warte auf eine Quest',
        'idle_b': 'Brich zu einer Quest auf: Hier erscheinen die möglichen Belohnungen mit ihren Chancen und am Ende '
                  'der Quest die, die du bekommen hast.',
        'last': 'Letzte Ziehung',
        'goals': 'Ziele', 'g_main': 'Hauptquest', 'g_sa': 'Nebenquest A', 'g_sb': 'Nebenquest B',
        'done': 'erfüllt', 'todo': 'nicht erfüllt',
        'skills': 'Fähigkeiten', 'none': 'keine, die die Belohnungen beeinflusst',
        'odds': 'Mögliche Belohnungen',
        'click': 'Klicke auf ein Objekt, um es als Ziel zu wählen (auch mehrere).',
        'col_item': 'Objekt', 'col_any': 'Kommt',
        'main': 'Haupt', 'extra': 'Extra', 'sub_a': 'Nebenquest A', 'sub_b': 'Nebenquest B',
        'breaks': 'Zerstörte Teile', 'capture': 'Fang', 'other': 'Sonstiges', 'others': 'Andere Monster',
        'target': 'Ziel: %s', 'target_p': 'Chance pro Versuch: %.1f %%  ·  im Schnitt 1 Versuch von %.1f',
        'target_none': 'Kein Ziel gewählt.',
        'target_never': 'Mit den bisher erfüllten Zielen kommt es nie.',
        'clear': 'Ziele entfernen',
        'arena': 'Arena: Die Chancen gelten für eine Goldmedaillen-Zeit (mit Silber oder ohne Medaille kommen '
                 'weniger Objekte).',
        'wait_roll': 'Warte auf die Ziehung: Sie erfolgt etwa 2 Sekunden nach dem Ende des Countdowns.',
        'failed': 'Die Quest wurde nicht erfüllt: keine Belohnungen.',
        'rolled': 'Gezogen!', 'hit': 'BEKOMMEN: %s',
        'miss': 'Nicht dabei. Lade den Status und versuche es erneut; mach während des Countdowns etwas anderes.',
        'attempts': 'Versuche bei dieser Quest: %d  ·  Treffer: %d',
        'notcounted': 'Zerstörte Teile, Fänge und andere Monster sind in den Chancen nicht enthalten.',
        'how': 'So geht\'s',
        'h1': 'Wenn „Hauptquest erfüllt!“ erscheint, erstelle einen Speicherstatus (Umschalt+F1).',
        'h2': 'Schneller geht es ohne Dolphins Geschwindigkeitslimit (Tab-Taste, falls nicht geändert).',
        'h3': 'Die App liest die Belohnungen in dem Moment, in dem das Spiel sie zieht, noch vor dem '
              'Ergebnisbildschirm, und sagt dir, ob dein Objekt dabei ist.',
        'h4': 'Wenn nicht, lade den Status (F1) und mach während des Countdowns etwas anderes: bewegen, angreifen, '
              'ein Objekt benutzen. Lädst du und tust nichts, kommt wieder dasselbe.',
        'h5': 'Keine Cheats, keine Änderungen am Spiel: nur Speicherstatus.',
        'us_note_live': '',
    },
}

BOXES = ('main', 'extra', 'sub_a', 'sub_b')
SECTIONS = ('main', 'extra', 'sub_a', 'sub_b', 'breaks', 'capture', 'other', 'others')


class RewardsApp(ui_kit.SaveApp):
    KEY = 'rewards'
    TITLE = {'it': 'Ricompense di Tri', 'en': 'Tri Rewards', 'fr': 'Récompenses de Tri', 'es': 'Recompensas de Tri',
             'de': 'Tri-Belohnungen'}
    TEXT = TEXT
    SIZE = (880, 940)
    LIVE_ONLY = True

    def __init__(self):
        self.D = rc.load_data()
        self.watch = rc.Watcher()
        super().__init__()

    def name(self, item):
        return rc.item_name(self.D, item, self.lang)

    def targets(self):
        return list(self.settings.get('targets', []))

    def toggle_target(self, item):
        t = self.targets()
        t.remove(item) if item in t else t.append(item)
        self.settings['targets'] = t
        ui_kit.save_settings(self.KEY, self.settings)
        self._sig = None

    def clear_targets(self):
        self.settings['targets'] = []
        ui_kit.save_settings(self.KEY, self.settings)
        self._sig = None

    # ---- model
    def from_save(self, block, ctx):
        return {'phase': 'offline'}

    def from_live(self, mem):
        m = self.watch.update(mem, self.targets())
        m.pop('new_roll', None)
        return m

    # ---- drawing
    def render(self, parent, m, ctx):
        ph = m['phase']
        if ph in ('offline', 'unsupported'):
            card = self.card(parent)
            card.pack(fill='x')
            ttk.Label(card, text=self.t('need_live' if ph == 'offline' else 'unsupported'), style='Card.TLabel',
                      wraplength=720, justify='left').pack(anchor='w')
            self.howto(parent)
            return
        area = self.scroll_area(parent)
        key = (ph, m.get('qid'))
        if key != getattr(self, '_scroll_key', None):     # a new screen starts at the top
            self._scroll_key, self._scroll = key, 0.0
        self._keep_scroll(area)
        if ph == 'idle':
            self.step_card(area, 1, self.t('s1'))
            card = self.card(area)
            card.pack(fill='x', pady=(10, 0))
            ttk.Label(card, text=self.t('idle_t'), style='H2.TLabel').pack(anchor='w')
            ttk.Label(card, text=self.t('idle_b'), style='Card.TLabel', wraplength=720,
                      justify='left').pack(anchor='w', pady=(6, 0))
            if m['last']:
                name, rolled, tg = m['last']
                self.rolled_card(area, rolled, tg, title=self.t('kv', self.t('last'), name) if name else self.t('last'))
            self.howto(area)
            return
        tg = m['targets']
        if ph == 'rolled':
            got = {i for lst in m['rolled'].values() for i, _ in lst}
            kind = ('ok', 's_hit') if tg and any(i in got for i in tg) else (('bad', 's_miss') if tg else (None, 's_none'))
            self.step_card(area, 4, self.t(kind[1]), tone=kind[0])
        elif ph == 'failed':
            self.step_card(area, 4, self.t('s_failed'), tone='bad')
        elif not tg:
            self.step_card(area, 2, self.t('s2'))
        elif not m['goals'][0]:
            self.step_card(area, 3, self.t('s3'))
        else:
            self.step_card(area, 4, self.t('s4'))
        self.quest_card(area, m)
        if ph == 'rolled':
            self.rolled_card(area, m['rolled'], tg, tries=m['tries'])
        elif m['tries'][0]:
            w = self.card(area)
            w.pack(fill='x', pady=(10, 0))
            ttk.Label(w, text=self.t('attempts', *m['tries']), style='CardMuted.TLabel').pack(anchor='w')
        self.target_card(area, m)
        self.odds_card(area, m)

    def _keep_scroll(self, area):
        """Redraws (a target clicked, a goal done) keep the scroll position instead of jumping to the top."""
        cv, sb = area.master, area.master.master.winfo_children()[-1]
        prev = getattr(self, '_scroll', None)
        if prev:
            self.after(50, lambda: cv.winfo_exists() and cv.yview_moveto(prev))

        def scrolled(lo, hi):
            try:
                sb.set(lo, hi)
                self._scroll = float(lo)
            except tk.TclError:
                pass
        cv.configure(yscrollcommand=scrolled)

    def step_card(self, parent, n, text, tone=None):
        C = self.C
        card = self.card(parent)
        card.pack(fill='x')
        top = tk.Frame(card, bg=C['surface'])
        top.pack(fill='x')
        ttk.Label(top, text=self.t('step_t'), style='H2.TLabel').pack(side='left')
        chips = tk.Frame(top, bg=C['surface'])
        chips.pack(side='right')
        for i, label in enumerate(self.t('chips').split('|'), 1):
            cur, past = i == n, i < n
            tk.Label(chips, text='%d  %s' % (i, label), font=self.F['badge'], padx=8, pady=2,
                     fg=C['surface'] if cur else (C['ok'] if past else C['muted']),
                     bg=C['sea'] if cur else (C['ok_soft'] if past else C['sunk'])).pack(side='left', padx=(6, 0))
        fg, bg = {'ok': (C['ok'], C['ok_soft']), 'bad': (C['bad'], C['bad_soft'])}.get(tone, (C['ink'], C['sea_soft']))
        tk.Label(card, text=self.t('step_n', n) + ' · ' + text, fg=fg, bg=bg, font=self.F['big'] if tone == 'ok' else
                 self.F['bold'], padx=10, pady=8, anchor='w', justify='left', wraplength=780).pack(fill='x', pady=(10, 0))

    def quest_card(self, parent, m):
        card = self.card(parent)
        card.pack(fill='x', pady=(10, 0))
        ttk.Label(card, text=m['quest'], style='H2.TLabel').pack(anchor='w')
        goals = [self.t('kv', self.t(k), self.t('done') if v else self.t('todo'))
                 for k, v in zip(('g_main', 'g_sa', 'g_sb'), m['goals']) if v is not None]
        ttk.Label(card, text='  ·  '.join(goals), style='Card.TLabel').pack(anchor='w', pady=(4, 0))
        sk = [rc.skill_name(self.D, k, self.lang) for k in (m['luck'], m['cat']) if k]
        ttk.Label(card, text=self.t('kv', self.t('skills'), ', '.join(sk) or self.t('none')),
                  style='Card.TLabel').pack(anchor='w')
        if m['arena']:
            ttk.Label(card, text=self.t('arena'), style='CardMuted.TLabel', wraplength=720,
                      justify='left').pack(anchor='w', pady=(4, 0))

    def target_card(self, parent, m):
        tc = self.card(parent)
        tc.pack(fill='x', pady=(10, 0))
        if not m['targets']:
            ttk.Label(tc, text=self.t('target_none'), style='Card.TLabel').pack(anchor='w')
            ttk.Label(tc, text=self.t('click'), style='CardMuted.TLabel').pack(anchor='w', pady=(2, 0))
            return
        ttk.Label(tc, text=self.t('target', ', '.join(self.name(i) for i in m['targets'])),
                  style='H2.TLabel', wraplength=720, justify='left').pack(anchor='w')
        p = m['tchance']
        ttk.Label(tc, text=self.t('target_p', p * 100, 1 / p) if p else self.t('target_never'),
                  style='Card.TLabel').pack(anchor='w', pady=(4, 0))
        ttk.Button(tc, text=self.t('clear'), command=self.clear_targets).pack(anchor='w', pady=(8, 0))

    def odds_card(self, parent, m):
        C = self.C
        oc = self.card(parent)
        oc.pack(fill='x', pady=(10, 0))
        ttk.Label(oc, text=self.t('odds'), style='H2.TLabel').pack(anchor='w')
        names = [self.t(k) for k, v in zip(('g_main', 'g_sa', 'g_sb'), m['assumed'])
                 if v and (k == 'g_main' or m['subs_count'])]
        ttk.Label(oc, text=self.t('assumed', ', '.join(names)), style='Card.TLabel').pack(anchor='w', pady=(2, 0))
        ttk.Label(oc, text=self.t('click') + '  ' + self.t('legend'), style='CardMuted.TLabel', wraplength=780,
                  justify='left').pack(anchor='w', pady=(2, 8))
        grid = tk.Frame(oc, bg=C['surface'])
        grid.pack(fill='x')
        boxes = [b for b in BOXES if any(d.get(b) for d in m['odds'].values())]
        for c, h in enumerate(('col_item', 'col_any') + tuple(boxes)):
            tk.Label(grid, text=self.t(h), bg=C['surface'], fg=C['muted'], font=self.F['bold'],
                     anchor='w' if c == 0 else 'e').grid(row=0, column=c, sticky='we', padx=(0, 14), pady=(0, 4))
        rows = sorted(m['odds'].items(), key=lambda kv: (-kv[1].get('any', 0), kv[0]))
        for r, (item, d) in enumerate(rows, 1):
            on = item in m['targets']
            bg = C['ok_soft'] if on else C['surface']
            cells = [('☑  ' if on else '☐  ') + self.name(item), '%.1f%%' % (d.get('any', 0) * 100)] + \
                    [('%.1f%%' % (d[b] * 100)) if d.get(b) else '' for b in boxes]
            for c, txt in enumerate(cells):
                lab = tk.Label(grid, text=txt, bg=bg, fg=C['ok'] if on else C['ink'],
                               font=self.F['bold'] if on or c == 1 else self.F['base'],
                               anchor='w' if c == 0 else 'e', cursor='hand2')
                lab.grid(row=r, column=c, sticky='we', padx=(0, 14))
                lab.bind('<Button-1>', lambda e, i=item: self.toggle_target(i))
                lab.bind('<Enter>', lambda e, row=r: self._hover(grid, row, True))
                lab.bind('<Leave>', lambda e, row=r: self._hover(grid, row, False))
        grid.columnconfigure(0, weight=1)

    def _hover(self, grid, row, on):
        for w in grid.grid_slaves(row=row):
            if not hasattr(w, '_bg'):
                w._bg = w.cget('bg')
            w.configure(bg=self.C['sunk'] if on and w._bg == self.C['surface'] else w._bg)

    def rolled_card(self, parent, rolled, targets, title=None, tries=None):
        C = self.C
        card = self.card(parent)
        card.pack(fill='x', pady=(10, 0))
        got = {i for lst in rolled.values() for i, _ in lst}
        hit = [i for i in targets if i in got]
        ttk.Label(card, text=title or self.t('rolled'), style='H2.TLabel').pack(anchor='w')
        if targets:
            if hit:
                tk.Label(card, text=self.t('hit', ', '.join(self.name(i) for i in hit)), bg=C['ok_soft'], fg=C['ok'],
                         font=self.F['big'], padx=10, pady=6, anchor='w').pack(fill='x', pady=(6, 6))
            else:
                tk.Label(card, text=self.t('miss'), bg=C['bad_soft'], fg=C['bad'], font=self.F['bold'], padx=10,
                         pady=6, anchor='w', justify='left', wraplength=700).pack(fill='x', pady=(6, 6))
        if tries:
            ttk.Label(card, text=self.t('attempts', *tries), style='CardMuted.TLabel').pack(anchor='w', pady=(0, 6))
        grid = tk.Frame(card, bg=C['surface'])
        grid.pack(fill='x')
        r = 0
        for sec in SECTIONS:
            if sec not in rolled:
                continue
            tk.Label(grid, text=self.t(sec), bg=C['surface'], fg=C['muted'], font=self.F['bold'],
                     anchor='nw').grid(row=r, column=0, sticky='nw', padx=(0, 16), pady=2)
            wrap = tk.Frame(grid, bg=C['surface'])
            wrap.grid(row=r, column=1, sticky='w')
            for k, (i, n) in enumerate(rolled[sec]):
                on = i in targets
                tk.Label(wrap, text='%s ×%d' % (self.name(i), n), bg=C['ok_soft'] if on else C['sunk'],
                         fg=C['ok'] if on else C['ink'], font=self.F['bold'] if on else self.F['base'],
                         padx=6, pady=1).grid(row=k // 4, column=k % 4, sticky='w', padx=(0, 6), pady=2)
            r += 1
        ttk.Label(card, text=self.t('notcounted'), style='CardMuted.TLabel').pack(anchor='w', pady=(6, 0))

    def howto(self, parent):
        card = self.card(parent)
        card.pack(fill='x', pady=(10, 0))
        ttk.Label(card, text=self.t('how'), style='H2.TLabel').pack(anchor='w')
        for k in ('h1', 'h2', 'h3', 'h4'):
            ttk.Label(card, text='• ' + self.t(k), style='Card.TLabel', wraplength=740,
                      justify='left').pack(anchor='w', pady=(4, 0))
        ttk.Label(card, text=self.t('h5'), style='CardMuted.TLabel', wraplength=740,
                  justify='left').pack(anchor='w', pady=(6, 0))


if __name__ == '__main__':
    RewardsApp().mainloop()
