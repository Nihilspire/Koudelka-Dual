package com.jack.koudelka;
final class CrashReport { static String last = ""; static void step(String s) { last = s; } static void step(String s, Throwable t) { last = s; } }
