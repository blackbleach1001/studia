#!/usr/bin/env python3
"""Fiszki → powtórki i „Sprawdź tę sekcję”.

1. Nadaje każdej fiszce stały identyfikator (talia:skrót pytania).
2. Przypisuje fiszki do sekcji notatek (Rozmowa — ręcznie; pozostałe —
   dopasowanie treści, w obrębie właściwego wykładu).
3. Zapisuje <przedmiot>/cards.js i assets/cards-index.js.
4. Wstawia do stron wykładów przyciski „Sprawdź tę sekcję” i „Sprawdź cały wykład”.

Uruchom po build_units.py:  python3 tools/build_cards.py [--show]
"""
import hashlib, json, math, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
SHOW = "--show" in sys.argv
SUBJECTS = {s["dir"]: s for s in json.loads((ROOT / "tools" / "subjects.json").read_text(encoding="utf-8"))}

# talie: katalog, plik fiszek, nazwa, reguła wyboru wykładu dla grupy pytań („src”)
DECKS = [
    {"dir": "rozmowa", "file": "zajecia-1-fiszki.html", "units": ["zajecia-1.html"],
     "manual": {1: "s1", 2: "s1", 3: "s1", 4: "s8", 5: "s8", 6: "s9", 7: "s10", 8: "s3",
                9: "s2", 10: "s4", 11: "s5", 12: "s6", 13: "s5", 14: "s7"}},
    {"dir": "rozmowa", "file": "zajecia-2-fiszki.html", "units": ["zajecia-2.html"],
     "manual": {1: 's1', 2: 's1', 3: 's2', 4: 's2', 5: 's3', 6: 's3', 7: 's4', 8: 's5', 9: 's6', 10: 's7', 11: 's8', 12: 's9', 13: 's10'}},
    {"dir": "rozmowa", "file": "zajecia-3-fiszki.html", "units": ["zajecia-3.html"],
     "manual": {1: 's1', 2: 's2', 3: 's2', 4: 's3', 5: 's4', 6: 's5', 7: 's5', 8: 's6', 9: 's6', 10: 's6', 11: 's6', 12: 's7', 13: 's7', 14: 's8', 15: 's8', 16: 's9'}},
    {"dir": "rozmowa", "file": "zajecia-4-fiszki.html", "units": ["zajecia-4.html"],
     "manual": {1: 's1', 2: 's1', 3: 's2', 4: 's3', 5: 's4', 6: 's5', 7: 's6', 8: 's6', 9: 's7', 10: 's7'}},
    {"dir": "rozmowa", "file": "zajecia-5-fiszki.html", "units": ["zajecia-5.html"],
     "manual": {1: 's2', 2: 's3', 3: 's4', 4: 's5', 5: 's6'}},
    {"dir": "rozmowa", "file": "zajecia-6-fiszki.html", "units": ["zajecia-6.html"],
     "manual": {1: 's1', 2: 's1', 3: 's2', 4: 's3', 5: 's3', 6: 's3', 7: 's3'}},
    {"dir": "edukacja", "file": "fiszki.html", "units": ["wyklad-1.html"],
     "manual": {1: "s1", 2: "s1", 3: "s1", 4: "s1", 5: "s2", 6: "s2", 7: "s2", 8: "s2", 9: "s3", 10: "s3",
                11: "s3", 12: "s4", 13: "s4", 14: "s5", 15: "s5", 16: "s6", 17: "s6", 18: "s6", 19: "s6", 20: 'p1', 21: 'p1', 22: 'p2', 23: 'p3', 24: 'p4', 25: 'p4', 26: 'p4', 27: 'p5', 28: 'p5', 29: 'p6', 30: 'e1', 31: 'e1', 32: 'e2', 33: 'e2', 34: 'e2', 35: 'e2', 36: 'e3', 37: 'e3', 38: 'e4'}},
    {"dir": "edukacja", "file": "wyklad-1-trusz-fiszki.html", "units": ["wyklad-1-trusz.html"],
     "manual": {1: 's1', 2: 's2', 3: 's2', 4: 's3', 5: 's3', 6: 's4', 7: 's5', 8: 's5', 9: 'p1', 10: 'p1', 11: 'p2', 12: 'p2', 13: 'p2', 14: 'p3', 15: 'p3', 16: 'p4', 17: 'p4', 18: 'p4', 19: 'p5', 20: 'p5', 21: 'p6'}},
    {"dir": "edukacja", "file": "wyklad-2-fiszki.html", "units": ["wyklad-2.html", "roznice.html"],
     "manual": {1: 'roznice.html#s1', 2: 'roznice.html#s1', 3: 'roznice.html#s1', 4: 'roznice.html#s1', 5: 'roznice.html#s2', 6: 'roznice.html#s2', 7: 'roznice.html#s2', 8: 'roznice.html#s3', 9: 'roznice.html#s3', 10: 'roznice.html#s3', 11: 'roznice.html#s3', 12: 'roznice.html#s4', 13: 's5', 14: 's5', 15: 's5', 16: 's5', 17: 's6', 18: 's6', 19: 's6', 20: 's7', 21: 's7', 22: 's7', 23: 'p1', 24: 'p1', 25: 'p2', 26: 'p3', 27: 'p3', 28: 'p3', 29: 'p4', 30: 'p4', 31: 'p5', 32: 'p5', 33: 'p6', 34: 'p6', 35: 'p6', 36: 'roznice.html#r1', 37: 'roznice.html#r1', 38: 'roznice.html#r1', 39: 'roznice.html#r2', 40: 'roznice.html#r2', 41: 'roznice.html#r2', 42: 'roznice.html#r3', 43: 'roznice.html#r3', 44: 'roznice.html#r3', 45: 'roznice.html#r3', 46: 'roznice.html#s1', 47: 'roznice.html#v1', 48: 'roznice.html#s2', 49: 'roznice.html#s3', 50: 'roznice.html#s3', 51: 'roznice.html#v2', 52: 'roznice.html#v2', 53: 'roznice.html#s4'}},
    {"dir": "edukacja", "file": "wyklad-3-fiszki.html", "units": ["trudnosci.html"],
     "manual": {1: 's1', 2: 's2', 3: 's2', 4: 's2', 5: 's3', 6: 's4', 7: 's5', 8: 's6', 9: 's6', 10: 'z1', 11: 'z1', 12: 'z2', 13: 'z2', 14: 'z2', 15: 'z3', 16: 'z3', 17: 'z4', 18: 'z4', 19: 'z4', 20: 'n1', 21: 'n1', 22: 'n1', 23: 'n2', 24: 'n2', 25: 'n2', 26: 'n3', 27: 'n3', 28: 'n3', 29: 'd1', 30: 'd1', 31: 'd2', 32: 'd2', 33: 'd3', 34: 'd3', 35: 'd3', 36: 'd4', 37: 'd4', 38: 'd4', 39: 'd5', 40: 'd5', 41: 'y1', 42: 'y1', 43: 'y2', 44: 'y2', 45: 'y3', 46: 'y3', 47: 'y4', 48: 'y4', 49: 'y4', 50: 'y5', 51: 'y5'}},
    {"dir": "edukacja", "file": "etyka-fiszki.html", "units": ["etyka.html"],
     "manual": {1: 'k1', 2: 'k1', 3: 'k2', 4: 'k2', 5: 'k2', 6: 'k3', 7: 'k3', 8: 'k4', 9: 'k4', 10: 'k5', 11: 'k5', 12: 'k5', 13: 'k6', 14: 'k6', 15: 'k6', 16: 'q1', 17: 'q1', 18: 'q2', 19: 'q2', 20: 'q3', 21: 'q3', 22: 'q4', 23: 'q4', 24: 'q5', 25: 'q5'}},
    {"dir": "edukacja", "file": "cwiczenia-1-fiszki.html", "units": ["cwiczenia-1.html"],
     "manual": {1: "s1", 2: "s1", 3: "s1", 4: "s2", 5: "s2", 6: "s2", 7: "s2", 8: "s2", 9: "s3", 10: "s3", 11: "s3", 12: "s3", 13: "s3", 14: "s4", 15: "s4", 16: "s4", 17: "s5", 18: "s5", 19: "s6", 20: "s7", 21: "s7", 22: "s7", 23: "s8", 24: "s8", 25: "s8", 26: "s9"}},
    {"dir": "edukacja", "file": "cwiczenia-2-fiszki.html", "units": ["cwiczenia-2.html"],
     "manual": {1: 's1', 2: 's1', 3: 's1', 4: 's1', 5: 's1', 6: 's1', 7: 's2', 8: 's2', 9: 's2', 10: 's2', 11: 's2', 12: 's2', 13: 's3', 14: 's3', 15: 's3', 16: 's3', 17: 's3', 18: 's3', 19: 's3', 20: 's4', 21: 's4', 22: 's4', 23: 's5', 24: 's5', 25: 's5', 26: 's5', 27: 's5', 28: 's5', 29: 's5', 30: 's6', 31: 's6', 32: 's6', 33: 's6', 34: 's6', 35: 's6', 36: 's6', 37: 's7', 38: 's7', 39: 's7', 40: 's7', 41: 's7', 42: 's8', 43: 's8', 44: 's8', 45: 's8', 46: 's8', 47: 's8', 48: 's8', 49: 's8'}},
    {"dir": "edukacja", "file": "cwiczenia-3-fiszki.html", "units": ["cwiczenia-3.html"],
     "manual": {1: 's1', 2: 's1', 3: 's2', 4: 's2', 5: 's3', 6: 's4', 7: 's4', 8: 's4', 9: 's5', 10: 's5', 11: 's5', 12: 's6', 13: 's6', 14: 's6', 15: 's6', 16: 's7', 17: 's7', 18: 's8', 19: 's8', 20: 's8', 21: 's8', 22: 's9', 23: 's10', 24: 's10', 25: 's10', 26: 's11', 27: 's11', 28: 's12', 29: 's12', 30: 's12'}},
    {"dir": "poznawcza", "file": "fiszki.html",
     "unit_by_src": [(r"rozdział 2", "wyklad-2.html"), (r"rozdział 3", "wyklad-3.html"), (r"rozdział [45]", "wyklad-4.html"), (r"rozdział 7", "wyklad-5.html"), (r"rozdział 8", "wyklad-6.html"),
                     (r"ćwiczenia 3", "cwiczenia-3.html"), (r"ćwiczenia 2", "cwiczenia-2.html"), (r"ćwiczenia", "cwiczenia-1.html"), (r".*", "wyklad-1.html")]},
    {"dir": "metodologia", "file": "wyklad-3-fiszki.html", "units": ["wyklad-3.html"],
     "manual": {1: 's1', 2: 's1', 3: 's1', 4: 's4', 5: 's4', 6: 's4', 7: 's5', 8: 's5', 9: 's5', 10: 's6', 11: 's6', 12: 's7', 13: 's7', 14: 's7', 15: 's7', 16: 's7', 17: 's7', 18: 's8', 19: 's7', 20: 's9', 21: 's9', 22: 's9', 23: 's9', 24: 's8', 25: 's8', 26: 's8', 27: 's8', 28: 's8', 29: 's8', 30: 's11', 31: 's11', 32: 's12', 33: 's10', 34: 's10', 35: 's13', 36: 's13', 37: 's2', 38: 's2', 39: 's2', 40: 's2', 41: 's3', 42: 's3', 43: 's7', 44: 's10', 45: 's11', 46: 'zr', 47: 'zr', 48: 'pt', 49: 'pt'}},
    {"dir": "metodologia", "file": "wyklad-4-fiszki.html", "units": ["wyklad-4.html"],
     "manual": {1: 's1', 2: 's1', 3: 's2', 4: 's2', 5: 's3', 6: 's3', 7: 's4', 8: 's4', 9: 's4', 10: 's5', 11: 's5', 12: 's5', 13: 's5', 14: 's5', 15: 's6', 16: 's6', 17: 's7', 18: 's8', 19: 's8', 20: 's8', 21: 's9', 22: 's9', 23: 's9', 24: 's10', 25: 's10', 26: 's10', 27: 's11', 28: 's11', 29: 's11', 30: 's11', 31: 's11', 32: 's11', 33: 'w1', 34: 'w1', 35: 'w1', 36: 'w2', 37: 'w2', 38: 'w2', 39: 'w2', 40: 'w3', 41: 'w3', 42: 'w3', 43: 'w4', 44: 'w4', 45: 'w4', 46: 'rg', 47: 'rg', 48: 'rg', 49: 'rg', 50: 'rg', 51: 'wybor', 52: 'wybor', 53: 'wybor', 54: 'pary', 55: 'pary'}},
    {"dir": "metodologia", "file": "wyklad-5-fiszki.html", "units": ["wyklad-5.html"],
     "manual": {1: 's1', 2: 's1', 3: 's2', 4: 's2', 5: 's2', 6: 's2', 7: 's2', 8: 's2', 9: 's2', 10: 's2', 11: 's2', 12: 's2', 13: 's2', 14: 's3', 15: 's3', 16: 's3', 17: 's3', 18: 's3', 19: 's3', 20: 's4', 21: 's4', 22: 's4', 23: 's4', 24: 's5', 25: 's5', 26: 's5', 27: 's5', 28: 's5', 29: 's6', 30: 's6', 31: 's6', 32: 's6', 33: 's6', 34: 'zr', 35: 'zr', 36: 'zr', 37: 'zr'}},
    {"dir": "metodologia", "file": "wyklad-6-fiszki.html", "units": ["wyklad-6.html"],
     "manual": {1: 's1', 2: 's1', 3: 's1', 4: 's1', 5: 's1', 6: 's1', 7: 's2', 8: 's2', 9: 's2', 10: 's2', 11: 's2', 12: 's2', 13: 's3', 14: 's3', 15: 's3', 16: 's3', 17: 's4', 18: 's4', 19: 's4', 20: 's4', 21: 's4', 22: 's4', 23: 's4', 24: 's5', 25: 's5', 26: 's5', 27: 's5', 28: 's5', 29: 's6', 30: 's6', 31: 's6', 32: 's6', 33: 'zr', 34: 'zr', 35: 'zr', 36: 'zr'}},
    {"dir": "metodologia", "file": "wyklad-7-fiszki.html", "units": ["wyklad-7.html"],
     "manual": {1: 's1', 2: 's1', 3: 's1', 4: 's1', 5: 's1', 6: 's1', 7: 's2', 8: 's2', 9: 's2', 10: 's2', 11: 's2', 12: 's3', 13: 's3', 14: 's3', 15: 's3', 16: 's3', 17: 's3', 18: 's3', 19: 's4', 20: 's4', 21: 's4', 22: 's4', 23: 's5', 24: 's5', 25: 's5', 26: 'zr', 27: 'zr', 28: 'zr', 29: 'pt'}},
    {"dir": "metodologia", "file": "wyklad-8-fiszki.html", "units": ["wyklad-8.html"],
     "manual": {1: 's1', 2: 's1', 3: 's2', 4: 's2', 5: 's2', 6: 's2', 7: 's2', 8: 's3', 9: 's3', 10: 's3', 11: 's3', 12: 's3', 13: 's3', 14: 's4', 15: 's4', 16: 's4', 17: 's4', 18: 's4', 19: 's4', 20: 's4', 21: 's5', 22: 's6', 23: 's6', 24: 's6', 25: 's7', 26: 's7', 27: 's7', 28: 's8', 29: 's8', 30: 's9', 31: 's9', 32: 's9', 33: 'zr', 34: 'zr', 35: 'zr', 36: 'zr'}},
    {"dir": "metodologia", "file": "cwiczenia-2-fiszki.html", "units": ["cwiczenia-2.html"],
     "manual": {1: 's1', 2: 's1', 3: 's2', 4: 's2', 5: 's3', 6: 's3', 7: 's4', 8: 's4', 9: 's4', 10: 's5', 11: 's5', 12: 's5', 13: 's6'}},
    {"dir": "metodologia", "file": "cwiczenia-3-fiszki.html", "units": ["cwiczenia-3.html"],
     "manual": {1: 's1', 2: 's1', 3: 's1', 4: 's2', 5: 's2', 6: 's3', 7: 's3', 8: 's3', 9: 's3', 10: 's3', 11: 's3', 12: 's4', 13: 's4', 14: 's4', 15: 's4', 16: 's4', 17: 's4', 18: 's5', 19: 's5', 20: 's5', 21: 's6', 22: 's6', 23: 's7', 24: 's7', 25: 's7', 26: 's7', 27: 's8', 28: 's8'}},
    {"dir": "metodologia", "file": "cwiczenia-4-fiszki.html", "units": ["cwiczenia-4.html"],
     "manual": {1: 's1', 2: 's1', 3: 's2', 4: 's2', 5: 's3', 6: 's3', 7: 's3', 8: 's3', 9: 's4', 10: 's4', 11: 's4', 12: 's5', 13: 's5', 14: 's5', 15: 's5', 16: 's6', 17: 's6', 18: 's6', 19: 's6', 20: 's7', 21: 's8', 22: 's8', 23: 's8', 24: 's8', 25: 's8', 26: 's9', 27: 's9', 28: 's9', 29: 's9'}},
    {"dir": "metodologia", "file": "cwiczenia-5-fiszki.html", "units": ["cwiczenia-5.html"],
     "manual": {1: 's1', 2: 's1', 3: 's1', 4: 's2', 5: 's2', 6: 's2', 7: 's3', 8: 's3', 9: 's4', 10: 's4', 11: 's5', 12: 's5', 13: 's5', 14: 's6', 15: 's6', 16: 's6', 17: 's7', 18: 's7', 19: 's7'}},
    {"dir": "metodologia", "file": "fiszki.html",
     "unit_by_src": [(r"wykład 2", "wyklad-2.html"), (r"ćwiczenia", "cwiczenia-1.html"), (r".*", "wyklad-1.html")]},
    {"dir": "kliniczna", "file": "wyklad-3-fiszki.html", "units": ["wyklad-3.html"],
     "manual": {1: 's2', 2: 's2', 3: 's2', 4: 's2', 5: 's3', 6: 's3', 7: 's3', 8: 's3', 9: 's4', 10: 's4', 11: 's1', 12: 's6', 13: 's6', 14: 's7', 15: 's7', 16: 's7', 17: 's7', 18: 's9', 19: 's1', 20: 's1', 21: 's1', 22: 's1', 23: 's3', 24: 's3', 25: 's3', 26: 's4', 27: 's4', 28: 's4', 29: 's5', 30: 's6', 31: 's6', 32: 's6', 33: 's7', 34: 's7', 35: 's7', 36: 's8', 37: 's10', 38: 's10', 39: 's10', 40: 's11', 41: 's11', 42: 's12', 43: 's12', 44: 's12', 45: 's13', 46: 's13', 47: 's13', 48: 's13'}},
    {"dir": "kliniczna", "file": "wyklad-4-fiszki.html", "units": ["wyklad-4.html"],
     "manual": {1: 's1', 2: 's1', 3: 's1', 4: 's2', 5: 's2', 6: 's2', 7: 's2', 8: 's3', 9: 's3', 10: 's3', 11: 's3', 12: 's3', 13: 's4', 14: 's5', 15: 's5', 16: 's6', 17: 's6', 18: 's6', 19: 's6', 20: 's7', 21: 's7', 22: 's7', 23: 's7', 24: 's8', 25: 's8', 26: 's9', 27: 's9', 28: 's9', 29: 's9', 30: 's9', 31: 's9', 32: 's9', 33: 's10', 34: 's10', 35: 's10', 36: 's10', 37: 's11', 38: 's11', 39: 's11', 40: 's11', 41: 's11', 42: 's11', 43: 's11', 44: 's11', 45: 's11', 46: 's11', 47: 's12', 48: 's12', 49: 's12', 50: 's12', 51: 's13', 52: 's13', 53: 's13', 54: 's13', 55: 's14', 56: 's14', 57: 's14', 58: 's14', 59: 's15', 60: 's15', 61: 's16', 62: 's16', 63: 's16', 64: 's16', 65: 's17', 66: 's17', 67: 's18', 68: 's18', 69: 's19', 70: 's19', 71: 's19', 72: 's20', 73: 's20', 74: 's20', 75: 's21', 76: 's21', 77: 's22', 78: 's22', 79: 's22', 80: 's23', 81: 's24', 82: 's24', 83: 's24', 84: 's25', 85: 's25'}},
    {"dir": "kliniczna", "file": "wyklad-5-fiszki.html", "units": ["wyklad-5.html"],
     "manual": {1: 's1', 2: 's1', 3: 's2', 4: 's2', 5: 's2', 6: 's2', 7: 's3', 8: 's3', 9: 's3', 10: 's3', 11: 's4', 12: 's4', 13: 's4', 14: 's4', 15: 's4', 16: 's4', 17: 's5', 18: 's5', 19: 's5', 20: 's5', 21: 's5', 22: 's5', 23: 's5', 24: 's6', 25: 's6', 26: 's6', 27: 's7', 28: 's7', 29: 's7', 30: 's7', 31: 's8', 32: 's8', 33: 's8', 34: 's9', 35: 's9', 36: 's9', 37: 's9', 38: 's10', 39: 's10', 40: 's10', 41: 's11', 42: 's11', 43: 's11', 44: 's12', 45: 's12'}},
    {"dir": "kliniczna", "file": "spoza-fiszki.html", "units": ["spoza.html"], "baza": True,
     "manual": {1: 's1', 2: 's1', 3: 's1', 4: 's1', 5: 's1', 6: 's1', 7: 's1', 8: 's1', 9: 's1', 10: 's1', 11: 's1', 12: 's1', 13: 's1', 14: 's1', 15: 's1', 16: 's1', 17: 's1', 18: 's1', 19: 's1', 20: 's1', 21: 's2', 22: 's2', 23: 's2', 24: 's2', 25: 's3', 26: 's3', 27: 's3', 28: 's3', 29: 's3', 30: 's3', 31: 's3', 32: 's3', 33: 's3', 34: 's3', 35: 's3', 36: 's3', 37: 's3', 38: 's4', 39: 's4', 40: 's4', 41: 's4', 42: 's4', 43: 's4', 44: 's4', 45: 's4', 46: 's4', 47: 's4', 48: 's4', 49: 's4', 50: 's4', 51: 's4', 52: 's4', 53: 's4', 54: 's4', 55: 's4', 56: 's4', 57: 's4', 58: 's5', 59: 's5', 60: 's5', 61: 's5', 62: 's5', 63: 's5', 64: 's5', 65: 's5', 66: 's5', 67: 's5', 68: 's5', 69: 's5', 70: 's5', 71: 's5', 72: 's5', 73: 's6', 74: 's6', 75: 's6', 76: 's6', 77: 's6', 78: 's6', 79: 's7', 80: 's7', 81: 's7', 82: 's7', 83: 's7', 84: 's7', 85: 's7', 86: 's7', 87: 's8', 88: 's8', 89: 's8', 90: 's8', 91: 's8', 92: 's8', 93: 's8', 94: 's8', 95: 's8', 96: 's8', 97: 's8', 98: 's8', 99: 's8', 100: 's8', 101: 's8', 102: 's8', 103: 's8', 104: 's8', 105: 's8', 106: 's8', 107: 's8'}},
    {"dir": "kliniczna", "file": "cwiczenia-1-fiszki.html", "units": ["cwiczenia-1.html"],
     "manual": {1: 's5', 2: 's5', 3: 's4', 4: 's2', 5: 's3', 6: 's3', 7: 's4', 8: 's2', 9: 's6', 10: 's6', 11: 's6', 12: 's6', 13: 's6', 14: 's6', 15: 's7', 16: 's7', 17: 's7', 18: 's7', 19: 's7', 20: 's7', 21: 's7', 22: 's7', 23: 's8', 24: 's8', 25: 's9', 26: 's9', 27: 's9', 28: 's9', 29: 's10', 30: 's10', 31: 's11', 32: 's12', 33: 's13'}},
    {"dir": "kliniczna", "file": "cwiczenia-2-fiszki.html", "units": ["cwiczenia-2.html"],
     "manual": {1: 's3', 2: 's3', 3: 's3', 4: 's3', 5: 's4', 6: 's4', 7: 's2', 8: 's6', 9: 's6', 10: 's7', 11: 's7', 12: 's7', 13: 's7', 14: 's2', 15: 's2', 16: 's2', 17: 's2', 18: 's3', 19: 's3', 20: 's3', 21: 's4', 22: 's4', 23: 's4', 24: 's5', 25: 's6', 26: 's6', 27: 's6', 28: 's7', 29: 's7', 30: 's7', 31: 's8', 32: 's9', 33: 's9', 34: 's9', 35: 's10', 36: 's10', 37: 's10', 38: 's10', 39: 's11', 40: 's11', 41: 's11', 42: 's11', 43: 's11', 44: 's12', 45: 's13', 46: 's13', 47: 's14', 48: 's14', 49: 's14', 50: 's14', 51: 's14', 52: 's14', 53: 's14', 54: 's15', 55: 's15', 56: 's15', 57: 's15', 58: 's15', 59: 's15', 60: 's15', 61: 's15', 62: 's15', 63: 's15', 64: 's16', 65: 's16', 66: 's16', 67: 's16', 68: 's17', 69: 's17', 70: 's17', 71: 's17', 72: 's18', 73: 's18', 74: 's18', 75: 's18'}},
    {"dir": "kliniczna", "file": "cwiczenia-fiszki.html", "units": ["cwiczenia-3.html"],
     "manual": {1: 's3', 2: 's3', 3: 's3', 4: 's3', 5: 's7', 6: 's7', 7: 's7', 8: 's7', 9: 's7', 10: 's8', 11: 's8', 12: 's8', 13: 's8', 14: 's8', 15: 's8', 16: 's8', 17: 's13', 18: 's13', 19: 's13', 20: 's11', 21: 's11', 22: 's11', 23: 's14', 24: 's14', 25: 's14', 26: 's14', 27: 's14', 28: 's2', 29: 's2', 30: 's9', 31: 's9', 32: 's9', 33: 's9', 34: 's10', 35: 's10', 36: 's10', 37: 's4', 38: 's4', 39: 's4', 40: 's4', 41: 's5', 42: 's5', 43: 's5', 44: 's6', 45: 's6', 46: 's6', 47: 's12', 48: 's12'}},
    {"dir": "kliniczna", "file": "cwiczenia-4-fiszki.html", "units": ["cwiczenia-4.html"],
     "manual": {1: 's2', 2: 's3', 3: 's3', 4: 's3', 5: 's4', 6: 's4', 7: 's4', 8: 's5', 9: 's6', 10: 's6', 11: 's7', 12: 's7', 13: 's7', 14: 's7', 15: 's8', 16: 's8', 17: 's9', 18: 's9', 19: 's9', 20: 's9', 21: 's9', 22: 's12', 23: 's12', 24: 's12', 25: 's2', 26: 's2', 27: 's4', 28: 's4', 29: 's4', 30: 's5', 31: 's5', 32: 's5', 33: 's6', 34: 's7', 35: 's7', 36: 's7', 37: 's7', 38: 's9', 39: 's10', 40: 's10', 41: 's11', 42: 's11'}},
    {"dir": "kliniczna", "file": "wyklad-2-dziedziny-fiszki.html", "units": ["wyklad-2-dziedziny.html"],
     "manual": {1: 's1', 2: 's1', 3: 's1', 4: 's1', 5: 's1', 6: 's1', 7: 's1', 8: 's2', 9: 's2', 10: 's2', 11: 's2', 12: 's2', 13: 's2', 14: 's2', 15: 's2', 16: 's2', 17: 's2', 18: 's3', 19: 's3', 20: 's3', 21: 's3', 22: 's3', 23: 's3', 24: 's3', 25: 's3', 26: 's4', 27: 's4', 28: 's4', 29: 's4', 30: 's4', 31: 's4', 32: 's4', 33: 's5', 34: 's5', 35: 's5', 36: 's5', 37: 's5', 38: 's5', 39: 's5', 40: 's5', 41: 's6', 42: 's6', 43: 's6', 44: 's6', 45: 's6', 46: 's6', 47: 's6', 48: 's6', 49: 's6', 50: 's6'}},
    {"dir": "praca", "file": "cwiczenia-1-fiszki.html", "units": ["cwiczenia-1.html"],
     "manual": {1: 's1', 2: 's1', 3: 's1', 4: 's2', 5: 's2', 6: 's2', 7: 's2', 8: 's3', 9: 's3', 10: 's3', 11: 's4', 12: 's4', 13: 's5', 14: 's5', 15: 's5', 16: 's5', 17: 's6', 18: 's6', 19: 's7', 20: 's7', 21: 's7', 22: 's8', 23: 's9', 24: 's9', 25: 's9', 26: 's10', 27: 's10', 28: 's11', 29: 's11', 30: 's11', 31: 's12', 32: 's12'}},
    {"dir": "praca", "file": "cwiczenia-2-fiszki.html", "units": ["cwiczenia-2.html"],
     "manual": {1: 's1', 2: 's2', 3: 's3', 4: 's3', 5: 's3', 6: 's4', 7: 's5', 8: 's5', 9: 's6', 10: 's6', 11: 's7', 12: 's7', 13: 's8', 14: 's8', 15: 's8', 16: 's8', 17: 's9', 18: 's9', 19: 's9', 20: 's9', 21: 's10', 22: 's10', 23: 's10', 24: 's10', 25: 's11', 26: 's11', 27: 's11', 28: 's12', 29: 's12', 30: 's12', 31: 's12'}},
    {"dir": "praca", "file": "wyklad-4-fiszki.html", "units": ["wyklad-4.html"]},
    {"dir": "praca", "file": "cwiczenia-3-fiszki.html", "units": ["cwiczenia-3.html"]},
    {"dir": "praca", "file": "cwiczenia-4-fiszki.html", "units": ["cwiczenia-4.html"]},
    {"dir": "praca", "file": "wyklad-3-fiszki.html", "units": ["wyklad-3.html"],
     "manual": {1: 's1', 2: 's1', 3: 's1', 4: 's1', 5: 's1', 6: 's1', 7: 's2', 8: 's2', 9: 's2', 10: 's2', 11: 's2', 12: 's3', 13: 's3', 14: 's3', 15: 's3', 16: 's3', 17: 's3', 18: 's3', 19: 's4', 20: 's4', 21: 's4', 22: 's4', 23: 's5', 24: 's5', 25: 's5', 26: 's5', 27: 's6', 28: 's6', 29: 's7', 30: 's7', 31: 's7', 32: 's8', 33: 's8', 34: 's8', 35: 's8', 36: 's9', 37: 's9', 38: 's9', 39: 's9', 40: 's10', 41: 's10', 42: 's10', 43: 's11', 44: 's11', 45: 's11'}},
    {"dir": "kliniczna", "file": "fiszki.html",
     "unit_by_src": [(r"podstawy|pojęcie zdrowia|modele zdrowia", ["wyklad-1.html"]),
                     (r"zastosowania|Heszen, Sęk, 2007", ["wyklad-2.html"]),
                     (r".*", ["wyklad-1.html", "wyklad-2.html"])]},
]

SKIP_SECTION = re.compile(r"sprawdź się|pytania kontrolne|wymagania z sylabusa|zaliczeni|literatura do|odniesienie do projektu|ściąga", re.I)
STOP = set("""oraz jest są się nie jak ale lub czy też tak przez przy dla jego jej ich ten tym tego która które który
jako może można gdy jeśli tylko także więc albo bardzo między poprzez czyli wtedy bez nad pod od do na we ze za
osoby osoba czym jakie jaki jaka jakie wymień podaj opisz wyjaśnij czym różni różnią""".split())

def text(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()

def toks(s):
    words = re.findall(r"[a-ząćęłńóśźż]{4,}", s.lower())
    return [w[:6] for w in words if w not in STOP]

def card_id(deck, q):
    return deck + ":" + hashlib.sha1(re.sub(r"\s+", " ", q).strip().encode()).hexdigest()[:8]

def load_cards(path):
    html = path.read_text(encoding="utf-8")
    m = re.search(r'(<script[^>]*\bid="cards"[^>]*>\s*)(.*?)(\s*</script>)', html, re.S)
    return html, m, json.loads(m.group(2).replace("<\\/", "</"))

# ---------- sekcje stron wykładów ----------
def sections(soup):
    """Zwraca listę (id, tytuł, element-kontener lub None, h2, tekst)."""
    out = []
    h2s = [h for h in soup.find_all("h2") if not h.find_parent(class_=["st-hero", "st-pager"])]
    for k, h in enumerate(h2s):
        title = text(h)
        cont = None
        for anc in h.parents:
            if anc.name in ("section", "details") and anc.get("id"):
                cont = anc; break
            if anc.name in ("main", "body") or (anc.get("class") and "unit-body" in anc.get("class")):
                break
        if cont is not None:
            sid, body = cont["id"], text(cont)
        else:
            sid = h.get("id") or f"sekcja-{k + 1}"
            h["id"] = sid
            parts, sib = [], h.next_sibling
            while sib is not None and not (getattr(sib, "name", None) == "h2"):
                if getattr(sib, "get_text", None):
                    parts.append(sib.get_text(" ", strip=True))
                sib = sib.next_sibling
            body = title + " " + " ".join(parts)
        out.append({"id": sid, "title": title, "cont": cont, "h2": h, "text": body})
    return out

def tfidf(docs):
    df = Counter()
    for d in docs:
        df.update(set(d))
    n = len(docs)
    def vec(tokens):
        tf = Counter(tokens)
        v = {t: (1 + math.log(c)) * math.log((n + 1) / (df.get(t, 0) + 1)) for t, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1
        return {t: x / norm for t, x in v.items()}
    return vec

def cos(a, b):
    return sum(x * b.get(t, 0) for t, x in a.items())

# ---------- przyciski ----------
ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true"><rect x="3" y="7" width="14" height="13" rx="2"/>'
        '<path d="M7 4h12a2 2 0 0 1 2 2v11"/></svg>')

def pl_q(n):
    return "pytanie" if n == 1 else ("pytania" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "pytań")

def check_html(ids, title, unit=False):
    n = len(ids)
    head = "Sprawdź cały wykład" if unit else "Sprawdź tę sekcję"
    if unit and title.startswith("Zajęcia"):
        head = "Sprawdź całe zajęcia"
    if unit and title.startswith("Ćwiczenia"):
        head = "Sprawdź całe ćwiczenia"
    return (f'<div class="st-check{" unit" if unit else ""}"><button type="button" data-check="{",".join(ids)}" '
            f'data-title="{title}">{ICON}<span class="st-check-tx"><b>{head}</b><span>{n} {pl_q(n)}</span></span></button></div>')

def ensure_scripts(soup, names, before=None):
    have = {Path(s["src"].split("?")[0]).name for s in soup.find_all("script", src=True)}
    anchor = None
    if before:
        anchor = soup.find("script", src=re.compile(re.escape(before)))
    for src in names:
        if Path(src).name in have:
            continue
        tag = soup.new_tag("script", src=src)
        if anchor is not None:
            anchor.insert_before(tag)
        else:
            soup.body.append(tag)

# ------------------------------------------------------------------
index = []
by_dir = defaultdict(list)      # wszystkie talie przedmiotu trafiają do jednego <przedmiot>/cards.js
for deck in DECKS:
    d = deck["dir"]
    deck_name = f'{d}/{Path(deck["file"]).stem}'
    fpath = ROOT / d / deck["file"]
    html, m, cards = load_cards(fpath)
    for c in cards:
        c["id"] = card_id(deck_name, c["q"])
        c.pop("unit", None); c.pop("sec", None)

    unit_files = deck.get("units") or sorted({x for _, u in deck["unit_by_src"] for x in (u if isinstance(u, list) else [u])})
    soups = {u: BeautifulSoup((ROOT / d / u).read_text(encoding="utf-8"), "html.parser") for u in unit_files}
    for s in soups.values():
        for old in s.select(".st-check"):
            old.decompose()
    secs = {u: [x for x in sections(soups[u]) if not SKIP_SECTION.search(x["title"])] for u in unit_files}

    # przypisanie
    if "manual" in deck:
        for i, c in enumerate(cards, 1):
            v = deck["manual"].get(i)
            if v and "#" in v:
                c["unit"], c["sec"] = v.split("#", 1)
            else:
                c["unit"], c["sec"] = unit_files[0], v
    else:
        all_secs = [(u, x) for u in unit_files for x in secs[u]]
        vec = tfidf([toks(x["text"]) for _, x in all_secs])
        svec = [(u, x, vec(toks(x["text"]))) for u, x in all_secs]
        for c in cards:
            cand_units = unit_files
            if "unit_by_src" in deck:
                for pat, u in deck["unit_by_src"]:
                    if re.search(pat, c.get("src", ""), re.I):
                        cand_units = u if isinstance(u, list) else [u]; break
            qv = vec(toks(c["q"] + " " + c["q"] + " " + re.sub("<[^>]+>", " ", c["a"])))
            scored = sorted(((cos(qv, v), u, x) for u, x, v in svec if u in cand_units), key=lambda t: -t[0])
            best = scored[0] if scored else (0, cand_units[0], None)
            second = scored[1][0] if len(scored) > 1 else 0
            c["unit"] = best[1]
            # sekcja tylko przy wyraźnym dopasowaniu; inaczej pytanie trafia do „cały wykład”
            c["sec"] = best[2]["id"] if best[2] and best[0] >= 0.16 and best[0] - second >= 0.02 else None
            if SHOW:
                print(f'{best[0]:.2f} {second:.2f} {c["unit"]:16} {(best[2]["title"][:38] if best[2] else "-"):38} | {"OK " if c["sec"] else "—  "}{c["q"][:70]}')

    # przyciski w notatkach
    for u in unit_files:
        soup = soups[u]
        unit_cards = [c for c in cards if c["unit"] == u]
        if not unit_cards:
            continue
        by_sec = defaultdict(list)
        for c in unit_cards:
            if c.get("sec"):
                by_sec[c["sec"]].append(c["id"])
        for x in sections(soup):
            ids = by_sec.get(x["id"])
            if not ids:
                continue
            btn = BeautifulSoup(check_html(ids, x["title"]), "html.parser")
            if x["cont"] is not None:
                body = x["cont"].find(class_=["body", "unit-body"], recursive=False) if x["cont"].name == "details" else None
                (body or x["cont"]).append(btn)
            else:
                # sekcja = nagłówek i rodzeństwo do następnego h2
                sib, last = x["h2"].next_sibling, x["h2"]
                while sib is not None and getattr(sib, "name", None) != "h2":
                    if getattr(sib, "name", None) and "sources" not in (sib.get("class") or []):
                        last = sib
                    sib = sib.next_sibling
                last.insert_after(btn)
        unit_meta = next((x for x in SUBJECTS[d]["units"] if x["file"] == u), {"label": "", "title": ""})
        whole = BeautifulSoup(check_html([c["id"] for c in unit_cards], unit_meta["label"], unit=True), "html.parser")
        pager = soup.select_one(".st-pager")
        footer = soup.select_one("footer.sources") or soup.select_one("main > footer, .wrap > footer, .page footer")
        if pager is not None:
            pager.insert_before(whole)
        elif footer is not None:
            footer.insert_before(whole)
        else:
            (soup.select_one("main") or soup.body).append(whole)
        # linki „Fiszki · N pytań” w notatkach prowadzą do testu z tego materiału
        for a in soup.select('.fiszki-link a, a[href$="fiszki.html"]'):
            a["href"] = f"test.html#{u}"
            a.string = "Test z tego materiału"
        ensure_scripts(soup, ["../assets/srs.js", "../assets/flashcards.js", "cards.js", "../assets/check.js"], before="reader.js")
        (ROOT / d / u).write_text(str(soup), encoding="utf-8")

    # talia: identyfikatory w pliku fiszek + skrypt srs.js
    new_json = json.dumps(cards, ensure_ascii=False, indent=0).replace("</", "<\\/")
    html = html[:m.start(2)] + new_json + html[m.end(2):]
    fs = BeautifulSoup(html, "html.parser")
    ensure_scripts(fs, ["../assets/srs.js"], before="flashcards.js")
    fpath.write_text(str(fs), encoding="utf-8")

    # u, s — wykład i sekcja (powtórki prowadzą do notatek, dystraktory z tego samego wykładu)
    # k — kluczowe punkty odpowiedzi (wpisane w talii): po odsłonięciu zaznaczasz, które pamiętałaś/eś
    # b — fiszka z bazy egzaminacyjnej (nie z materiałów); test z materiałów jej nie losuje
    by_dir[d].extend({k: c[k] for k in ("id", "q", "a", "src", "k") if c.get(k)} | {"u": c["unit"], "s": c.get("sec") or ""}
                     | ({"b": 1} if deck.get("baza") else {}) for c in cards)
    sec_index = []
    for u in unit_files:
        unit_meta = next((x for x in SUBJECTS[d]["units"] if x["file"] == u), {"label": "", "title": ""})
        titles = {x["id"]: x["title"] for x in sections(soups[u])}
        groups = defaultdict(list)
        for c in cards:
            if c["unit"] == u:
                groups[c.get("sec") or ""].append(c["id"])
        for s, ids in groups.items():
            sec_index.append({"u": u, "s": s, "ul": unit_meta["label"],
                              "t": titles.get(s) or unit_meta.get("title") or unit_meta["label"], "ids": ids})
    index.append({"deck": deck_name, "dir": d, "href": f'{d}/{deck["file"]}', "name": SUBJECTS[d]["name"],
                  "short": SUBJECTS[d]["short"], "hsl": SUBJECTS[d]["hsl"], "ids": [c["id"] for c in cards], "secs": sec_index})
    mapped = sum(1 for c in cards if c.get("sec"))
    print(f"{deck_name}: {len(cards)} fiszek, {mapped} przypisanych do sekcji")

# przełącznik źródła pytań: odpytywanie z materiałów ↔ baza egzaminacyjna (ten sam w build_baza.py)
SRC_NAV = ('<nav class="st-src" aria-label="Źródło pytań"><a href="test.html"{mat}>Z materiałów</a>'
           '<a href="baza.html"{baza}>Z bazy egzaminacyjnej</a></nav>\n')

for d, all_cards in by_dir.items():
    (ROOT / d / "cards.js").write_text(
        "window.STUDIA_CARDS=" + json.dumps(all_cards, ensure_ascii=False) + ";\n", encoding="utf-8")
    # test z przedmiotu (zamiast osobnych stron z fiszkami na stronie przedmiotu)
    subj = SUBJECTS[d]
    h, s, l = subj["hsl"]
    units = [{"u": u["file"], "label": u["label"], "title": u["title"]} for u in subj["units"] if u["kind"] not in ("info", "sum")]
    # długości testu: domyślnie 10/20/wszystkie; Rozmowa ma też 2 pytania jak na wejściówce
    lens = f' data-lengths="{",".join(map(str, subj["test_lengths"]))}"' if subj.get("test_lengths") else ""
    n_mat = sum(1 for c in all_cards if not c.get("b"))
    src_nav = SRC_NAV.format(mat=' aria-current="page"', baza="") if (ROOT / "tools" / "src" / "baza" / f"{d}.json").exists() else ""
    (ROOT / d / "test.html").write_text(f"""<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow">
<title>Odpytywanie · {subj["name"]}</title>
<link rel="apple-touch-icon" href="../assets/icon-180.png">
<link rel="stylesheet" href="../assets/study.css">
<style>:root{{--st-h:{h};--st-s:{s}%;--st-l:{l}%}}</style>
</head>
<body>
<div class="page">
<header class="hero">
<h1>Odpytywanie</h1>
<p class="meta">{subj["name"]} · {n_mat} {pl_q(n_mat)} z materiałów</p>
</header>
{src_nav}<main id="test"></main>
</div>
<script id="test-units" type="application/json"{lens}>{json.dumps(units, ensure_ascii=False)}</script>
<script src="../assets/srs.js"></script>
<script src="../assets/cards-index.js"></script>
<script src="../assets/flashcards.js"></script>
<script src="cards.js"></script>
<script src="../assets/test.js"></script>
<script src="../assets/reader.js" data-home="../" data-back="./" data-back-label="{subj["short"]}" data-title="Odpytywanie" data-nodock></script>
</body>
</html>
""", encoding="utf-8")

(ROOT / "assets" / "cards-index.js").write_text(
    "window.STUDIA_INDEX=" + json.dumps(index, ensure_ascii=False) + ";\n", encoding="utf-8")
