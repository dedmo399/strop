"""
Strop Core — Macro Templates, Storage, and Syntax Builders
Provides gaming & productivity macro definitions, builder utilities,
JSON storage management, and serializers compatible with input-remapper-2.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Optional

from strop_core.logger import get_logger

logger = get_logger("strop.macros")


MACRO_TEMPLATES: List[Dict[str, Any]] = [
    # Gaming Combos & Combat
    {
        "id": "tpl_bullet_jump",
        "category": "Gaming",
        "title": "Warframe - Bullet Jump",
        "icon": "⚡",
        "macro": "modify(Control_L, wait(20).key_down(space).wait(100).key_up(space))",
        "label": "BulletJump",
        "desc": "Warframe Bullet Jump using native modify(): Holds Ctrl -> 20ms -> Space (100ms)",
        "mapping_type": "macro",
        "built_in": True
    },
    {
        "id": "tpl_bullet_jump_seq",
        "category": "Gaming",
        "title": "Warframe - Bullet Jump (Explicit)",
        "icon": "⚡",
        "macro": "key_down(Control_L).wait(20).key_down(space).wait(100).key_up(space).key_up(Control_L)",
        "label": "BulletJump",
        "desc": "Warframe Bullet Jump explicit key sequence: Ctrl down -> 20ms -> Space down -> 100ms -> Space up -> Ctrl up",
        "mapping_type": "macro",
        "built_in": True
    },
    {
        "id": "tpl_slide_attack",
        "category": "Gaming",
        "title": "Warframe - Slide Attack / Spin",
        "icon": "⚔️",
        "macro": "modify(Control_L, wait(50).key_down(e).wait(50).key_up(e))",
        "label": "SlideAttack",
        "desc": "Warframe Slide Melee Spin: Holds Ctrl -> 50ms -> E (50ms)",
        "mapping_type": "macro",
        "built_in": True
    },

    {
        "id": "tpl_slide_attack_repeat",
        "category": "Gaming",
        "title": "Warframe - Slide Attack (Loop x5)",
        "icon": "🔄",
        "macro": "repeat(5, key_down(Control_L).wait(50).key_down(e).wait(50).key_up(e).key_up(Control_L).wait(250))",
        "label": "SlideLoop",
        "desc": "Warframe continuous slide attack loop sequence",
        "mapping_type": "macro",
        "built_in": True
    },

    {
        "id": "tpl_ability_combo",
        "category": "Gaming",
        "title": "Quick Melee / Cast (E + Q)",
        "icon": "⚔️",
        "macro": "key(e).wait(40).key(q)",
        "label": "Ability Combo",
        "desc": "Fast sequence execution of melee and tactical ability",
        "mapping_type": "macro",
        "built_in": True
    },
    {
        "id": "tpl_dash",
        "category": "Gaming",
        "title": "Double-Tap Dash (W + W)",
        "icon": "⏩",
        "macro": "key(w).wait(30).key(w)",
        "label": "Dash",
        "desc": "Instant double tap forward dash / dodge",
        "mapping_type": "macro",
        "built_in": True
    },
    {
        "id": "tpl_reload_switch",
        "category": "Gaming",
        "title": "Quick Reload & Switch (R + 1)",
        "icon": "🔄",
        "macro": "key(r).wait(100).key(1)",
        "label": "Reload/Switch",
        "desc": "Reloads primary weapon and switches to weapon 1",
        "mapping_type": "macro",
        "built_in": True
    },


    # Productivity & Streaming
    {
        "id": "tpl_discord_mute",
        "category": "Productivity",
        "title": "Discord Mute Toggle",
        "icon": "🎙️",
        "macro": "Control_L + Shift_L + m",
        "label": "Discord Mute",
        "desc": "Standard hotkey combo to mute/unmute Discord microphone",
        "mapping_type": "key_macro",
        "built_in": True
    },
    {
        "id": "tpl_discord_deafen",
        "category": "Productivity",
        "title": "Discord Deafen Toggle",
        "icon": "🎧",
        "macro": "Control_L + Shift_L + d",
        "label": "Discord Deafen",
        "desc": "Standard hotkey combo to deafen/undeafen Discord audio",
        "mapping_type": "key_macro",
        "built_in": True
    },
    {
        "id": "tpl_obs_record",
        "category": "Productivity",
        "title": "OBS Record / Stream",
        "icon": "📹",
        "macro": "Control_L + Shift_L + F12",
        "label": "OBS Record",
        "desc": "Triggers global hotkey for OBS stream/recording capture",
        "mapping_type": "key_macro",
        "built_in": True
    },
    {
        "id": "tpl_term_paste",
        "category": "Productivity",
        "title": "Terminal Copy & Paste",
        "icon": "📋",
        "macro": "Control_L + Shift_L + v",
        "label": "Term Paste",
        "desc": "Linux terminal clipboard paste (Ctrl+Shift+V)",
        "mapping_type": "key_macro",
        "built_in": True
    },
    {
        "id": "tpl_screenshot",
        "category": "Productivity",
        "title": "Quick Screenshot Area",
        "icon": "📸",
        "macro": "Super_L + Shift_L + s",
        "label": "Screenshot",
        "desc": "Takes interactive regional screen capture",
        "mapping_type": "key_macro",
        "built_in": True
    },
]


def get_macros_file_path() -> Path:
    """Returns path to user custom macros storage (~/.config/strop/macros.json or $XDG_CONFIG_HOME/strop/macros.json)."""
    from strop_core.presets import get_strop_config_dir
    p = get_strop_config_dir() / "macros.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _validate_macro_library(data: Any) -> Optional[str]:
    if not isinstance(data, list):
        return "macro library must be a JSON list"
    seen = set()
    for index, record in enumerate(data):
        if not isinstance(record, dict):
            return f"macro {index + 1} must be an object"
        for field in ("id", "title", "macro"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                return f"macro {index + 1} has an invalid {field}"
        if record["id"] in seen:
            return f"duplicate macro ID: {record['id']}"
        seen.add(record["id"])
    return None


def validate_macro_expression(macro: str) -> Optional[str]:
    """Validate balanced syntax locally and, when installed, with input-remapper."""
    if not isinstance(macro, str) or not macro.strip():
        return "Macro expression cannot be empty."
    try:
        _split_macro_tokens(macro)
    except ValueError as exc:
        return str(exc)
    validator = (
        "import json,sys\n"
        "try:\n from inputremapper.injection.macros.parse import Parser\n"
        "except ImportError:\n sys.exit(42)\n"
        "value=json.load(sys.stdin)\n"
        "if Parser.is_this_a_macro(value): Parser.parse(value, verbose=False)\n"
    )
    try:
        result = subprocess.run([sys.executable, "-c", validator], input=json.dumps(macro),
                                text=True, capture_output=True, timeout=3)
    except (OSError, subprocess.TimeoutExpired):
        return "Could not validate macro with input-remapper."
    if result.returncode in (0, 42):
        return None
    detail = (result.stderr or result.stdout).strip().splitlines()
    return detail[-1][-300:] if detail else "input-remapper rejected this macro."


def get_user_macros() -> List[Dict[str, Any]]:
    """Reads custom user macros from ~/.config/strop/macros.json."""
    fpath = get_macros_file_path()
    if not fpath.exists() or fpath.stat().st_size == 0:
        return []
    try:
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
            error = _validate_macro_library(data)
            if error:
                logger.warning(f"Ignoring invalid macro library: {error}")
                return []
            reserved_ids = {macro["id"] for macro in MACRO_TEMPLATES}
            macros = []
            for record in data:
                macro = dict(record)
                if macro["id"] in reserved_ids:
                    macro["id"] = f"customized_{macro['id']}"
                    macro["built_in"] = False
                try:
                    macro["macro"] = normalize_macro_to_input_remapper(macro["macro"])
                except ValueError as exc:
                    logger.warning(f"Skipping malformed custom macro {macro.get('id')!r}: {exc}")
                    continue
                macros.append(macro)
            if len({macro["id"] for macro in macros}) != len(macros):
                logger.warning("Ignoring macro library with duplicate IDs after built-in migration.")
                return []
            return macros
    except Exception as e:
        logger.warning(f"Failed to read custom macros: {e}")
    return []




def save_user_macros(macros: List[Dict[str, Any]]) -> bool:
    """Saves user custom macros list to ~/.config/strop/macros.json."""
    from strop_core.presets import _atomic_write_json, _locked_json_file
    fpath = get_macros_file_path()
    error = _validate_macro_library(macros)
    if error:
        logger.error(f"Refusing to save invalid macro library: {error}")
        return False
    try:
        with _locked_json_file(fpath):
            if fpath.exists() and fpath.stat().st_size > 0:
                with fpath.open("r", encoding="utf-8") as existing:
                    prior = json.load(existing)
                if _validate_macro_library(prior):
                    logger.error("Refusing to replace an invalid existing macro library.")
                    return False
            _atomic_write_json(fpath, macros)
        return True
    except Exception as e:
        logger.error(f"Failed to save custom macros: {e}")
        return False


def load_all_macros() -> List[Dict[str, Any]]:
    """Returns immutable built-ins followed by user-owned macros."""
    return [dict(m) for m in MACRO_TEMPLATES] + [dict(m) for m in get_user_macros()]



def save_or_update_macro(macro_dict: Dict[str, Any]) -> bool:
    """Saves a new macro or updates an existing one in user storage."""
    from strop_core.presets import _locked_json_file
    if not isinstance(macro_dict, dict):
        return False
    raw_macro = macro_dict.get("macro", "")
    if not isinstance(raw_macro, str):
        return False
    orig_dict = macro_dict
    macro_dict = dict(macro_dict)
    try:
        macro_dict["macro"] = normalize_macro_to_input_remapper(raw_macro)
    except ValueError:
        return False
    if validate_macro_expression(macro_dict["macro"]):
        return False
    m_id = macro_dict.get("id")
    if not m_id:
        m_id = "macro_" + os.urandom(4).hex()
        macro_dict["id"] = m_id
    if m_id in {macro["id"] for macro in MACRO_TEMPLATES} or macro_dict.get("built_in"):
        logger.error("Refusing to overwrite a built-in macro.")
        return False

    fpath = get_macros_file_path()
    with _locked_json_file(fpath):
        user_macros = get_user_macros()
        updated = False
        for i, m in enumerate(user_macros):
            if m.get("id") == m_id:
                user_macros[i] = macro_dict
                updated = True
                break
        if not updated:
            user_macros.append(macro_dict)

        saved = save_user_macros(user_macros)
    if saved:
        orig_dict["id"] = m_id
    return saved


def delete_custom_macro(macro_id: str) -> bool:
    """Deletes a custom macro by ID from user storage."""
    from strop_core.presets import _locked_json_file
    if not isinstance(macro_id, str) or not macro_id:
        return False
    if macro_id in {macro["id"] for macro in MACRO_TEMPLATES}:
        return False
    fpath = get_macros_file_path()
    with _locked_json_file(fpath):
        user_macros = get_user_macros()
        filtered = [m for m in user_macros if m.get("id") != macro_id]
        return save_user_macros(filtered)


def _split_macro_tokens(s: str) -> List[str]:
    """Splits a macro expression by '+' or '.' delimiters outside parentheses and quotes."""
    tokens = []
    curr = []
    paren_depth = 0
    in_quote = None
    escaped = False

    for c in s:
        if in_quote:
            curr.append(c)
            if escaped:
                escaped = False
            elif c == "\\":
                escaped = True
            elif c == in_quote:
                in_quote = None
        elif c in ('"', "'"):
            in_quote = c
            curr.append(c)
        elif c == '(':
            paren_depth += 1
            curr.append(c)
        elif c == ')':
            if paren_depth == 0:
                raise ValueError("Unmatched closing parenthesis in macro expression.")
            paren_depth -= 1
            curr.append(c)
        elif (c == '+' or c == '.') and paren_depth == 0:
            token = "".join(curr).strip()
            if token:
                tokens.append(token)
            curr = []
        else:
            curr.append(c)

    if in_quote:
        raise ValueError("Unclosed quote in macro expression.")
    if paren_depth:
        raise ValueError("Unclosed parenthesis in macro expression.")
    token = "".join(curr).strip()
    if token:
        tokens.append(token)
    return tokens


def parse_dsl_sequence(seq_str: str) -> List[str]:
    """
    Parses a macro sequence in dotted DSL format or '+' format into individual steps,
    safely preserving nested functions and string arguments.
    """
    if not seq_str or not seq_str.strip():
        return []
    import re
    clean_str = seq_str.strip().replace("\n", " ")
    raw_tokens = _split_macro_tokens(clean_str)

    tokens = []
    for tok in raw_tokens:
        tok_clean = tok.strip()
        m_func = re.match(r'^([a-zA-Z_]\w*)\s*\((.*)\)$', tok_clean, re.DOTALL)
        if m_func:
            func = m_func.group(1).lower()
            arg = m_func.group(2).strip()
            if len(arg) >= 2 and arg[0] == arg[-1] and arg[0] in ('"', "'"):
                arg = arg[1:-1]
            if func in ("wait", "sleep", "delay"):
                val = arg if ("ms" in arg or "s" in arg) else f"{arg}ms"
                tokens.append(val)
            elif func in ("key", "tap", "press"):
                tokens.append(arg)
            elif func in ("key_down", "hold", "down"):
                tokens.append(f"key_down({arg})" if not arg.startswith("key_down") else arg)
            elif func in ("key_up", "release", "up"):
                tokens.append(f"key_up({arg})" if not arg.startswith("key_up") else arg)
            elif func in ("mouse", "click"):
                tokens.append(f"mouse({arg})" if not arg.startswith("mouse") else arg)
            elif func == "wheel":
                tokens.append(f"wheel({arg})" if not arg.startswith("wheel") else arg)
            elif func == "run":
                tokens.append(tok_clean)
            else:
                tokens.append(tok_clean)
        else:
            tokens.append(tok_clean)

    return tokens


def normalize_macro_to_input_remapper(macro_str: str) -> str:
    """
    Converts custom chained macro strings or plus syntax with macros into valid input-remapper syntax.
    e.g. 'key_down(Control_L) + 25ms + key_down(space)...' -> 'key_down(Control_L).wait(25).key_down(space)...'
    Safely preserves commands with dots inside arguments (like run("echo 1.2.3")) and nested calls.
    """
    import re
    s = (macro_str or "").strip()
    if not s:
        return s
    raw_tokens = _split_macro_tokens(s)

    # If it's a single key symbol without sequence or function calls:
    if not any(c in s for c in ("+", ".", "(", ")")) and not s.lower().endswith("ms"):
        return s

    # If it's a simple key combination like 'Control_L + space' without function calls:
    if "+" in s and "(" not in s and ")" not in s and not re.search(r'(?:^|[+.\s])\d+\s*ms(?:$|[+.\s])', s, re.IGNORECASE):
        return s

    if not raw_tokens:
        return s

    tokens = []
    for tok in raw_tokens:
        tok_clean = tok.strip()
        m_ms = re.match(r'^(\d+)\s*ms$', tok_clean, re.IGNORECASE)
        m_wait = re.match(r'^wait\(\s*(\d+)(?:ms)?\s*\)$', tok_clean, re.IGNORECASE)
        m_func = re.match(r'^([a-zA-Z_]\w*)\s*\((.*)\)$', tok_clean, re.DOTALL)

        if m_ms:
            tokens.append(f"wait({m_ms.group(1)})")
        elif m_wait:
            tokens.append(f"wait({m_wait.group(1)})")
        elif m_func:
            fn, arg = m_func.group(1), m_func.group(2).strip()
            if fn == "wait" and arg.lower().endswith("ms"):
                arg = arg[:-2].strip()
            tokens.append(f"{fn}({arg})")
        else:
            tokens.append(f"key({tok_clean})")

    return ".".join(tokens)



def build_macro_string(steps: List[str]) -> str:
    """Builds a formatted input-remapper macro string from a list of steps and delays."""
    tokens = []
    for s in steps:
        s_clean = s.strip()
        if not s_clean:
            continue
        if s_clean.lower().endswith("ms") and s_clean[:-2].strip().isdigit():
            num = s_clean[:-2].strip()
            tokens.append(f"wait({num})")
        elif s_clean.startswith("wait(") and s_clean.endswith(")"):
            inner = s_clean[5:-1].strip()
            if inner.lower().endswith("ms"):
                inner = inner[:-2].strip()
            tokens.append(f"wait({inner})")
        elif "(" in s_clean and s_clean.endswith(")"):
            tokens.append(s_clean)
        else:
            tokens.append(f"key({s_clean})")

    return ".".join(tokens)


def parse_macro_steps(macro_str: str) -> List[str]:
    """Parses a macro string into individual components using DSL or '+' separators."""
    return parse_dsl_sequence(macro_str)
