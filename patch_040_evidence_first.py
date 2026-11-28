#!/usr/bin/env python3
"""
Patch 040 -- evidence-first answering (Todd's precision sequence).

  his words -> search the relevant sources -> recover the established
  meaning -> compare with current context -> respond to the request

Evidence found in the 2026-10-16 session:
  1. "what is BSTM-X" printed an unrelated library chunk under RELATED
     (first hit, first 200 chars, never checked against the question).
  2. generate() failures (timeout, server down) were returned with
     success=False but cognitive_response() used the error text as the
     ANSWER, and fell back to boilerplate synthesizers.
  3. "who am I to you" had no route -> 240 s model call -> timeout.

Changes (additive, backups <file>.040.bak):
  NEW core/precision/evidence_first.py  (+ __init__, + tests)
  engine._answer_ecosystem_terms : RELATED only if the chunk really
                                   contains the term, sentence-bounded
  engine.cognitive_response      : search sources first; term with no
                                   evidence -> honest UNKNOWN reply (no
                                   model call); model failure never shown
                                   as an answer; ungrounded model answers
                                   replaced by an extract of the sources;
                                   grounded answers carry a Sources line
  engine._answer_impl            : "model: <question>" = explicit,
                                   labelled, unverified model answer

Run from repo root: python3 patch_040_evidence_first.py
Requires patches 037-039. Idempotent.
"""
import base64
import os
import py_compile
import shutil
import subprocess
import sys

NEW_FILES = {'core/precision/__init__.py': '', 'core/precision/evidence_first.py': 'IiIiCmNvcmUvcHJlY2lzaW9uL2V2aWRlbmNlX2ZpcnN0LnB5CgpUb2RkJ3MgcHJlY2lzaW9uIHNlcXVlbmNlLCBtYWRlIGV4ZWN1dGFibGU6CgogICAgaGlzIHdvcmRzIC0+IHNlYXJjaCB0aGUgcmVsZXZhbnQgc291cmNlcyAtPiByZWNvdmVyIHRoZSBlc3RhYmxpc2hlZAogICAgbWVhbmluZyAtPiBjb21wYXJlIHdpdGggY3VycmVudCBjb250ZXh0IC0+IHJlc3BvbmQgdG8gdGhlIGFjdHVhbCByZXF1ZXN0CgpOb3RoaW5nIGhlcmUgZ2VuZXJhdGVzIGxhbmd1YWdlLiBJdCBvbmx5IGRlY2lkZXMgd2hhdCB0aGUgZXZpZGVuY2UKc3VwcG9ydHMsIHNvIHRoZSBlbmdpbmUgbmV2ZXIgYW5zd2VycyBmcm9tIGZpbGxlcjoKCiAgLSBrZXlfdGVybXMoKTogdGhlIHdvcmRzIGluIFRvZGQncyBtZXNzYWdlIHRoYXQgY2FycnkgbWVhbmluZwogIC0gYnVpbGRfcGFjaygpOiBzZWFyY2ggZXZlcnkgYXZhaWxhYmxlIHNvdXJjZSBmb3IgdGhvc2Ugd29yZHMgYW5kIGtlZXAKICAgIG9ubHkgaXRlbXMgdGhhdCByZWFsbHkgY29udGFpbiB0aGVtICh3aXRoIGEgc2VudGVuY2UtYm91bmRlZCBleGNlcnB0KQogIC0gdW5rbm93bl9yZXBseSgpOiAiVU5LTk9XTiBzdGF5cyBVTktOT1dOIiAtLSBzYXlzIHdoYXQgd2FzIHNlYXJjaGVkCiAgICBhbmQgd2hhdCB3YXMgbm90IGZvdW5kLCBpbnN0ZWFkIG9mIGd1ZXNzaW5nCiAgLSBleHRyYWN0aXZlX3JlcGx5KCk6IGFuc3dlciBzdHJhaWdodCBmcm9tIHRoZSBzb3VyY2VzIHdoZW4gdGhlIG1vZGVsCiAgICBpcyBkb3duIG9yIGl0cyBhbnN3ZXIgaXMgbm90IHN1cHBvcnRlZAogIC0gaXNfZ3JvdW5kZWQoKTogY2hlY2sgYSBtb2RlbCBhbnN3ZXIgYWdhaW5zdCB0aGUgZXZpZGVuY2UgcGFjawoiIiIKCmZyb20gX19mdXR1cmVfXyBpbXBvcnQgYW5ub3RhdGlvbnMKCmltcG9ydCByZQpmcm9tIGRhdGFjbGFzc2VzIGltcG9ydCBkYXRhY2xhc3MsIGZpZWxkCmZyb20gdHlwaW5nIGltcG9ydCBEaWN0LCBJdGVyYWJsZSwgTGlzdAoKU1RPUFdPUkRTID0gZnJvemVuc2V0KAogICAgIiIiYSBhYm91dCBhYm92ZSBhZnRlciBhZ2FpbiBhbGwgYWxzbyBhbSBhbiBhbmQgYW55IGFyZSBhcyBhdCBiZQogICAgYmVjYXVzZSBiZWVuIGJlZm9yZSBiZWluZyBiZWxvdyBiZXR3ZWVuIGJvdGggYnV0IGJ5IGNhbiBjb3VsZCBkaWQgZG8KICAgIGRvZXMgZG9pbmcgZG93biBkdXJpbmcgZWFjaCBmZXcgZm9yIGZyb20gZnVydGhlciBoYWQgaGFzIGhhdmUgaGF2aW5nCiAgICBoZSBoZXIgaGVyZSBoZXJzIGhpbSBoaXMgaG93IGkgaWYgaW4gaW50byBpcyBpdCBpdHMganVzdCBtZSBtb3JlIG1vc3QKICAgIG15IG5vIG5vciBub3Qgbm93IG9mIG9mZiBvbiBvbmNlIG9ubHkgb3Igb3RoZXIgb3VyIG91dCBvdmVyIG93biBzYW1lCiAgICBzaGUgc2hvdWxkIHNvIHNvbWUgc3VjaCB0aGFuIHRoYXQgdGhlIHRoZWlyIHRoZW0gdGhlbiB0aGVyZSB0aGVzZQogICAgdGhleSB0aGlzIHRob3NlIHRocm91Z2ggdG8gdG9vIHVuZGVyIHVudGlsIHVwIHZlcnkgd2FzIHdlIHdlcmUgd2hhdAogICAgd2hlbiB3aGVyZSB3aGljaCB3aGlsZSB3aG8gd2hvbSB3aHkgd2lsbCB3aXRoIHdvdWxkIHlvdSB5b3VyIHlvdXJzCiAgICB0ZWxsIHNob3cgZ2l2ZSBzYXkgc2FpZCBwbGVhc2UgbGV0IGtub3cgdGhpbmsgd2FudCBuZWVkIGxpa2UgZ2V0IGdvdAogICAgbWFrZSBtYWRlIG9rIG9rYXkgeWVzIG5vIGhlbGxvIGhleSB0aGFua3MgdGhhbmsgdG9kZCBkaWdpdGFsIGdlbmVzaXMKICAgIHlvdXJzZWxmIG15c2VsZiBzb21ldGhpbmcgYW55dGhpbmcgZXZlcnl0aGluZyBsZXRzIGRvbnQgY2FudCBhYm91dAogICAgcmVhbGx5IG1heWJlIG11Y2ggbWFueSB0ZWxsIHRhbGsgZXhwbGFpbiBkZXNjcmliZSByaWdodCBub3cgdG9kYXkKICAgIGFnYWluIHN0aWxsIGFsc28gZXZlbiBldmVyIG5ldmVyIGFsd2F5cyIiIi5zcGxpdCgpCikKCiMgbmV1dHJhbCB3b3JkcyBpbiBhIG1vZGVsIGFuc3dlciAoZG8gbm90IGNvdW50IGZvciBvciBhZ2FpbnN0IGdyb3VuZGluZykKQ09NTU9OID0gZnJvemVuc2V0KAogICAgIiIiaGVscCBoZWxwcyB1c2UgdXNlZCB1c2luZyBwcm92aWRlIHByb3ZpZGVzIHByb3ZpZGVkIHdvcmsgd29ya3MKICAgIHdvcmtpbmcgc3lzdGVtIHN5c3RlbXMgYmFzZWQgdGhpbmcgdGhpbmdzIHdheSB3YXlzIG1ha2UgbWFrZXMgbWFkZQogICAgYWJsZSBhYmlsaXR5IGFsbG93IGFsbG93cyBpbmNsdWRlIGluY2x1ZGVzIGluY2x1ZGluZyBwYXJ0IHBhcnRzIG5ldwogICAgZ29vZCBncmVhdCB3ZWxsIGJldHRlciBiZXN0IGltcG9ydGFudCBtYWluIGtleSBkaWZmZXJlbnQgc2VlIHNlZW4KICAgIHNlZSBmb3VuZCBmaW5kIGZpbmRpbmcgbG9vayBsb29raW5nIGxvb2sgdHJ5IHRyeWluZyB0aW1lIHRpbWVzIG5lZWQKICAgIG5lZWRzIG5lZWRlZCBjb21lIGNvbWVzIGdvaW5nIGdvIGdvZXMgdGFrZSB0YWtlcyBnaXZlIGdpdmVzIGdpdmVuCiAgICB1bmRlcnN0YW5kIHVuZGVyc3RhbmRpbmcgaW5mb3JtYXRpb24gZGF0YSBwcm9jZXNzIHByb2Nlc3NlcyBoZWxwCiAgICBoZXJlIHRoZXJlIHllcyBzdXJlIGhhcHB5IGdsYWQgYXNzaXN0IGFzc2lzdGFuY2UgdG9kYXkgYXNrIGFza2luZwogICAgcXVlc3Rpb24gcXVlc3Rpb25zIGFuc3dlciBhbnN3ZXJzIHBvc3NpYmxlIGxpa2VseSBjdXJyZW50bHkKICAgIGN1cnJlbnRseSByZWNvcmRlZCByZWNvcmQgcmVjb3JkcyBzb3VyY2Ugc291cmNlcyIiIi5zcGxpdCgpCikKClNIT1JUX09LID0gZnJvemVuc2V0KHsiYWkiLCAibWwiLCAicGMiLCAiaWQiLCAib3MifSkKCl9UT0tFTiA9IHJlLmNvbXBpbGUociJbYS16MC05XVthLXowLTlcLSddKiIpCl9ESUFHUkFNID0gcmUuY29tcGlsZSgiW1x1MjE5MC1cdTIxZmZcdTI1MDAtXHUyNWZmXHUyNjAwLVx1MjdiZl0iKQoKCmRlZiBjbGVhbih0ZXh0OiBzdHIpIC0+IHN0cjoKICAgICIiIlN0cmlwIGRpYWdyYW0vYm94IGNoYXJhY3RlcnMgYW5kIGNvbGxhcHNlIHdoaXRlc3BhY2UuIiIiCiAgICByZXR1cm4gcmUuc3ViKHIiXHMrIiwgIiAiLCBfRElBR1JBTS5zdWIoIiAiLCB0ZXh0IG9yICIiKSkuc3RyaXAoKQoKCmRlZiBzdWJzdGFudGl2ZSh0ZXh0OiBzdHIsIG1pbmltdW06IGludCA9IDYpIC0+IGJvb2w6CiAgICAiIiJBIHJlYWwgc2VudGVuY2UtbGlrZSBleGNlcnB0LCBub3QgYSBoZWFkaW5nIG9yIGEgZGlhZ3JhbS4iIiIKICAgIHdvcmRzID0gW3QgZm9yIHQgaW4gdG9rZW5zKHRleHQpIGlmIHN1bShjLmlzYWxwaGEoKSBmb3IgYyBpbiB0KSA+PSAzXQogICAgcmV0dXJuIGxlbih3b3JkcykgPj0gbWluaW11bQoKCmRlZiB0b2tlbnModGV4dDogc3RyKSAtPiBMaXN0W3N0cl06CiAgICBvdXQgPSBbXQogICAgZm9yIHQgaW4gX1RPS0VOLmZpbmRhbGwoKHRleHQgb3IgIiIpLmxvd2VyKCkpOgogICAgICAgIHQgPSB0LnN0cmlwKCItJyIpCiAgICAgICAgaWYgdC5lbmRzd2l0aCgiJ3MiKToKICAgICAgICAgICAgdCA9IHRbOi0yXQogICAgICAgIGlmIHQ6CiAgICAgICAgICAgIG91dC5hcHBlbmQodCkKICAgIHJldHVybiBvdXQKCgpkZWYgc3RlbSh3b3JkOiBzdHIpIC0+IHN0cjoKICAgIHcgPSB3b3JkCiAgICBmb3Igc3VmIGluICgiaW5nIiwgImVkIiwgImVzIiwgInMiKToKICAgICAgICBpZiBsZW4odykgPiBsZW4oc3VmKSArIDMgYW5kIHcuZW5kc3dpdGgoc3VmKToKICAgICAgICAgICAgcmV0dXJuIHdbOiAtbGVuKHN1ZildCiAgICByZXR1cm4gdwoKCmRlZiBrZXlfdGVybXMobWVzc2FnZTogc3RyKSAtPiBMaXN0W3N0cl06CiAgICBzZWVuLCBvdXQgPSBzZXQoKSwgW10KICAgIGZvciB0IGluIHRva2VucyhtZXNzYWdlKToKICAgICAgICBpZiB0IGluIFNUT1BXT1JEUzoKICAgICAgICAgICAgY29udGludWUKICAgICAgICBpZiBsZW4odCkgPCAzIGFuZCB0IG5vdCBpbiBTSE9SVF9PSzoKICAgICAgICAgICAgY29udGludWUKICAgICAgICBpZiB0IG5vdCBpbiBzZWVuOgogICAgICAgICAgICBzZWVuLmFkZCh0KQogICAgICAgICAgICBvdXQuYXBwZW5kKHQpCiAgICByZXR1cm4gb3V0CgoKQGRhdGFjbGFzcwpjbGFzcyBJdGVtOgogICAgc291cmNlOiBzdHIKICAgIGxhYmVsOiBzdHIKICAgIHRleHQ6IHN0cgogICAgbWF0Y2hlZDogTGlzdFtzdHJdCiAgICBzY29yZTogZmxvYXQKCgpAZGF0YWNsYXNzCmNsYXNzIFBhY2s6CiAgICB0ZXJtczogTGlzdFtzdHJdID0gZmllbGQoZGVmYXVsdF9mYWN0b3J5PWxpc3QpCiAgICBpdGVtczogTGlzdFtJdGVtXSA9IGZpZWxkKGRlZmF1bHRfZmFjdG9yeT1saXN0KQogICAgdW5tYXRjaGVkOiBMaXN0W3N0cl0gPSBmaWVsZChkZWZhdWx0X2ZhY3Rvcnk9bGlzdCkKCiAgICBAcHJvcGVydHkKICAgIGRlZiBjb3ZlcmFnZShzZWxmKSAtPiBmbG9hdDoKICAgICAgICBpZiBub3Qgc2VsZi50ZXJtczoKICAgICAgICAgICAgcmV0dXJuIDEuMAogICAgICAgIHJldHVybiAxLjAgLSBsZW4oc2VsZi51bm1hdGNoZWQpIC8gbGVuKHNlbGYudGVybXMpCgoKZGVmIHNuaXBwZXRfZm9yKGNvbnRlbnQ6IHN0ciwgbWF0Y2hlZDogSXRlcmFibGVbc3RyXSwgd2lkdGg6IGludCA9IDI4MCkgLT4gc3RyOgogICAgdGV4dCA9IGNsZWFuKGNvbnRlbnQpCiAgICBpZiBub3QgdGV4dDoKICAgICAgICByZXR1cm4gIiIKICAgIGxvdyA9IHRleHQubG93ZXIoKQogICAgcG9zID0gLTEKICAgIGZvciBtIGluIG1hdGNoZWQ6CiAgICAgICAgcCA9IGxvdy5maW5kKG0ubG93ZXIoKSkKICAgICAgICBpZiBwID09IC0xOgogICAgICAgICAgICBwID0gbG93LmZpbmQoc3RlbShtLmxvd2VyKCkpKQogICAgICAgIGlmIHAgIT0gLTEgYW5kIChwb3MgPT0gLTEgb3IgcCA8IHBvcyk6CiAgICAgICAgICAgIHBvcyA9IHAKICAgIGlmIHBvcyA9PSAtMToKICAgICAgICBwb3MgPSAwCiAgICBzdGFydCA9IDAKICAgIGZvciBtYXJrIGluICgiLiAiLCAiISAiLCAiPyAiLCAiOiAiKToKICAgICAgICBrID0gdGV4dC5yZmluZChtYXJrLCAwLCBwb3MpCiAgICAgICAgaWYgayAhPSAtMSBhbmQgayArIDIgPiBzdGFydDoKICAgICAgICAgICAgc3RhcnQgPSBrICsgMgogICAgaWYgcG9zIC0gc3RhcnQgPiAxNjA6CiAgICAgICAgc3RhcnQgPSBtYXgoc3RhcnQsIHRleHQucmZpbmQoIiAiLCAwLCBwb3MgLSAxMjApICsgMSkKICAgIGNodW5rID0gdGV4dFtzdGFydDpdCiAgICBpZiBsZW4oY2h1bmspIDw9IHdpZHRoOgogICAgICAgIHJldHVybiBjaHVuawogICAgY3V0ID0gY2h1bmtbOndpZHRoXQogICAgZW5kID0gbWF4KGN1dC5yZmluZCgiLiAiKSwgY3V0LnJmaW5kKCIhICIpLCBjdXQucmZpbmQoIj8gIikpCiAgICBpZiBlbmQgPj0gd2lkdGggLy8gMjoKICAgICAgICByZXR1cm4gY3V0WzogZW5kICsgMV0KICAgIHJldHVybiBjdXRbOiBjdXQucmZpbmQoIiAiKV0ucnN0cmlwKCIsOzoiKSArICIuLi4iCgoKZGVmIF9jYW5kaWRhdGUoaXRlbSkgLT4gRGljdFtzdHIsIHN0cl06CiAgICAiIiJOb3JtYWxpc2UgYSBsaWJyYXJ5L3dvcmtzcGFjZSBldmlkZW5jZSBkaWN0IG9yIGFuIGV4dHJhIHNvdXJjZS4iIiIKICAgIGlmIG5vdCBpc2luc3RhbmNlKGl0ZW0sIGRpY3QpOgogICAgICAgIHJldHVybiB7fQogICAgY29udGVudCA9IGl0ZW0uZ2V0KCJjb250ZW50Iikgb3IgaXRlbS5nZXQoInRleHQiKSBvciAiIgogICAgaWYgbm90IGlzaW5zdGFuY2UoY29udGVudCwgc3RyKSBvciBub3QgY29udGVudC5zdHJpcCgpOgogICAgICAgIHJldHVybiB7fQogICAgbGFiZWwgPSBpdGVtLmdldCgibGFiZWwiKQogICAgaWYgbm90IGxhYmVsOgogICAgICAgIGZuYW1lID0gaXRlbS5nZXQoImZpbGVuYW1lIikKICAgICAgICBsYWJlbCA9IGYibGlicmFyeTp7Zm5hbWV9IiBpZiBmbmFtZSBlbHNlICgKICAgICAgICAgICAgZiJ7aXRlbS5nZXQoJ3NvdXJjZScsICdldmlkZW5jZScpfSIKICAgICAgICApCiAgICByZXR1cm4gewogICAgICAgICJzb3VyY2UiOiBzdHIoaXRlbS5nZXQoInNvdXJjZSIsICJldmlkZW5jZSIpKSwKICAgICAgICAibGFiZWwiOiBzdHIobGFiZWwpLAogICAgICAgICJjb250ZW50IjogY29udGVudCwKICAgIH0KCgpkZWYgYnVpbGRfcGFjayhtZXNzYWdlOiBzdHIsIGV2aWRlbmNlOiBJdGVyYWJsZSwgZXh0cmE6IEl0ZXJhYmxlID0gKCksCiAgICAgICAgICAgICAgIG1heF9pdGVtczogaW50ID0gNCkgLT4gUGFjazoKICAgIHRlcm1zID0ga2V5X3Rlcm1zKG1lc3NhZ2UpCiAgICBwYWNrID0gUGFjayh0ZXJtcz10ZXJtcykKICAgIGlmIG5vdCB0ZXJtczoKICAgICAgICByZXR1cm4gcGFjawoKICAgIG1zZ19ub3JtID0gcmUuc3ViKHIiXHMrIiwgIiAiLCAobWVzc2FnZSBvciAiIikubG93ZXIoKSkuc3RyaXAoKQogICAgdGVybV9zdGVtcyA9IHt0OiBzdGVtKHQpIGZvciB0IGluIHRlcm1zfQogICAgZm91bmQ6IExpc3RbSXRlbV0gPSBbXQogICAgc2Vlbl90ZXh0ID0gc2V0KCkKCiAgICBmb3IgcmF3IGluIGxpc3QoZXZpZGVuY2Ugb3IgW10pICsgbGlzdChleHRyYSBvciBbXSk6CiAgICAgICAgY2FuZCA9IF9jYW5kaWRhdGUocmF3KQogICAgICAgIGlmIG5vdCBjYW5kOgogICAgICAgICAgICBjb250aW51ZQogICAgICAgIGNhbmRbImNvbnRlbnQiXSA9IGNsZWFuKGNhbmRbImNvbnRlbnQiXSkKICAgICAgICBub3JtID0gY2FuZFsiY29udGVudCJdLmxvd2VyKCkKICAgICAgICBpZiBub3JtID09IG1zZ19ub3JtIG9yIG5vcm0gaW4gc2Vlbl90ZXh0OgogICAgICAgICAgICBjb250aW51ZQogICAgICAgIHN0ZW1zID0ge3N0ZW0odCkgZm9yIHQgaW4gdG9rZW5zKGNhbmRbImNvbnRlbnQiXSl9CiAgICAgICAgbWF0Y2hlZCA9IFt0IGZvciB0IGluIHRlcm1zIGlmIHRlcm1fc3RlbXNbdF0gaW4gc3RlbXNdCiAgICAgICAgaWYgbm90IG1hdGNoZWQ6CiAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgc2NvcmUgPSBsZW4obWF0Y2hlZCkgLyBsZW4odGVybXMpCiAgICAgICAgaWYgbm90IChsZW4odGVybXMpID09IDEgb3Igc2NvcmUgPj0gMC4zNCBvciBsZW4obWF0Y2hlZCkgPj0gMik6CiAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgX3NuaXAgPSBzbmlwcGV0X2ZvcihjYW5kWyJjb250ZW50Il0sIG1hdGNoZWQpCiAgICAgICAgaWYgbm90IHN1YnN0YW50aXZlKF9zbmlwKToKICAgICAgICAgICAgY29udGludWUKICAgICAgICBzZWVuX3RleHQuYWRkKG5vcm0pCiAgICAgICAgZm91bmQuYXBwZW5kKAogICAgICAgICAgICBJdGVtKAogICAgICAgICAgICAgICAgc291cmNlPWNhbmRbInNvdXJjZSJdLAogICAgICAgICAgICAgICAgbGFiZWw9Y2FuZFsibGFiZWwiXSwKICAgICAgICAgICAgICAgIHRleHQ9X3NuaXAsCiAgICAgICAgICAgICAgICBtYXRjaGVkPW1hdGNoZWQsCiAgICAgICAgICAgICAgICBzY29yZT1zY29yZSwKICAgICAgICAgICAgKQogICAgICAgICkKCiAgICBmb3VuZC5zb3J0KGtleT1sYW1iZGEgaTogaS5zY29yZSwgcmV2ZXJzZT1UcnVlKQogICAgcGFjay5pdGVtcyA9IGZvdW5kWzptYXhfaXRlbXNdCiAgICBjb3ZlcmVkID0ge3QgZm9yIGkgaW4gcGFjay5pdGVtcyBmb3IgdCBpbiBpLm1hdGNoZWR9CiAgICBwYWNrLnVubWF0Y2hlZCA9IFt0IGZvciB0IGluIHRlcm1zIGlmIHQgbm90IGluIGNvdmVyZWRdCiAgICByZXR1cm4gcGFjawoKCmRlZiBwcm92ZW5hbmNlX2xpbmUocGFjazogUGFjaykgLT4gc3RyOgogICAgbGFiZWxzOiBMaXN0W3N0cl0gPSBbXQogICAgZm9yIGkgaW4gcGFjay5pdGVtczoKICAgICAgICBpZiBpLmxhYmVsIG5vdCBpbiBsYWJlbHM6CiAgICAgICAgICAgIGxhYmVscy5hcHBlbmQoaS5sYWJlbCkKICAgIHJldHVybiAiU291cmNlczogIiArICIsICIuam9pbihsYWJlbHNbOjRdKSBpZiBsYWJlbHMgZWxzZSAiIgoKCmRlZiB1bmtub3duX3JlcGx5KHBhY2s6IFBhY2ssIHNlYXJjaGVkOiBMaXN0W3N0cl0pIC0+IHN0cjoKICAgIHNhaWQgPSAiLCAiLmpvaW4oIlx1MjAxYyIgKyB0ICsgIlx1MjAxZCIgZm9yIHQgaW4gcGFjay50ZXJtc1s6NF0pCiAgICByZXR1cm4gKAogICAgICAgIGYiSSBoYXZlIG5vdGhpbmcgcmVjb3JkZWQgYWJvdXQge3NhaWR9LiAiCiAgICAgICAgZiJJIHNlYXJjaGVkOiB7JywgJy5qb2luKHNlYXJjaGVkKX0uXG4iCiAgICAgICAgIklmIHlvdSB0ZWxsIG1lIHdoYXQgaXQgbWVhbnMsIHNheSBcInJlbWVtYmVyIHRoYXQgLi4uXCIgYW5kIEkgIgogICAgICAgICJ3aWxsIGtlZXAgaXQuIFRvIGdldCBhbiB1bnZlcmlmaWVkIGFuc3dlciBmcm9tIHRoZSBsb2NhbCBtb2RlbCAiCiAgICAgICAgImFsb25lLCBzdGFydCB5b3VyIG1lc3NhZ2Ugd2l0aCBcIm1vZGVsOlwiLiIKICAgICkKCgpkZWYgZXh0cmFjdGl2ZV9yZXBseShwYWNrOiBQYWNrLCBub3RlOiBzdHIgPSAiIikgLT4gc3RyOgogICAgbGluZXMgPSBbIkZyb20gbXkgc291cmNlczoiXQogICAgZm9yIGkgaW4gcGFjay5pdGVtc1s6M106CiAgICAgICAgbGluZXMuYXBwZW5kKGYiLSBbe2kubGFiZWx9XSB7aS50ZXh0fSIpCiAgICBpZiBwYWNrLnVubWF0Y2hlZDoKICAgICAgICBsaW5lcy5hcHBlbmQoCiAgICAgICAgICAgICJOb3QgZm91bmQgaW4gbXkgc291cmNlczogIiArICIsICIuam9pbihwYWNrLnVubWF0Y2hlZFs6NF0pICsgIi4iCiAgICAgICAgKQogICAgaWYgbm90ZToKICAgICAgICBsaW5lcy5hcHBlbmQoZiIoe25vdGV9KSIpCiAgICByZXR1cm4gIlxuIi5qb2luKGxpbmVzKQoKCmRlZiBtb2RlbF9kb3duX3JlcGx5KHdoeTogc3RyKSAtPiBzdHI6CiAgICB3aHkgPSAod2h5IG9yICJubyByZXNwb25zZSIpLnN0cmlwKCkuc3BsaXRsaW5lcygpWzBdWzoxMjBdCiAgICByZXR1cm4gKAogICAgICAgIGYiTXkgbG9jYWwgbW9kZWwgZGlkIG5vdCBhbnN3ZXIgKHt3aHl9KSwgc28gSSBjYW5ub3QgY2hhdCBmcmVlbHkgIgogICAgICAgICJyaWdodCBub3cuIEkgY2FuIHN0aWxsIGFuc3dlciBmcm9tIHJlY29yZGVkIGtub3dsZWRnZTogYXNrIGFib3V0ICIKICAgICAgICAiQlNUTSwgQlNUTS1YLCBhIGRlcGFydG1lbnQsIG9yIHNvbWV0aGluZyB5b3UgdG9sZCBtZSB0byByZW1lbWJlci4iCiAgICApCgoKZGVmIGlzX2dyb3VuZGVkKGFuc3dlcjogc3RyLCBwYWNrOiBQYWNrLCBtZXNzYWdlOiBzdHIsCiAgICAgICAgICAgICAgICB0aHJlc2hvbGQ6IGZsb2F0ID0gMC4zNSkgLT4gYm9vbDoKICAgIGFsbG93ZWQgPSBzZXQoKQogICAgZm9yIGkgaW4gcGFjay5pdGVtczoKICAgICAgICBhbGxvd2VkLnVwZGF0ZShzdGVtKHQpIGZvciB0IGluIHRva2VucyhpLnRleHQpKQogICAgYWxsb3dlZC51cGRhdGUoc3RlbSh0KSBmb3IgdCBpbiB0b2tlbnMobWVzc2FnZSkpCiAgICB3b3JkcyA9IFsKICAgICAgICBzdGVtKHQpIGZvciB0IGluIHRva2VucyhhbnN3ZXIpCiAgICAgICAgaWYgbGVuKHQpID49IDQgYW5kIHQgbm90IGluIFNUT1BXT1JEUyBhbmQgdCBub3QgaW4gQ09NTU9OCiAgICBdCiAgICBpZiBub3Qgd29yZHM6CiAgICAgICAgcmV0dXJuIFRydWUKICAgIGhpdCA9IHN1bSgxIGZvciB3IGluIHdvcmRzIGlmIHcgaW4gYWxsb3dlZCkKICAgIHJldHVybiBoaXQgLyBsZW4od29yZHMpID49IHRocmVzaG9sZAo=', 'tests/test_precision_evidence_first.py': 'aW1wb3J0IHN5cwppbXBvcnQgdHlwZXMKaW1wb3J0IHVuaXR0ZXN0CmZyb20gdW5pdHRlc3QubW9jayBpbXBvcnQgTWFnaWNNb2NrLCBwYXRjaAoKaWYgInlmaW5hbmNlIiBub3QgaW4gc3lzLm1vZHVsZXM6CiAgICBzeXMubW9kdWxlc1sieWZpbmFuY2UiXSA9IHR5cGVzLk1vZHVsZVR5cGUoInlmaW5hbmNlIikKCmZyb20gY29yZS5wcmVjaXNpb24gaW1wb3J0IGV2aWRlbmNlX2ZpcnN0IGFzIHBmCgpCU1RNWCA9ICgKICAgICJCU1RNLVggaXMgQlNUTSdzIHRyYWRpbmcgdGVjaG5vbG9neSBlY29zeXN0ZW0gKERlcGFydG1lbnQgMDIpLiAiCiAgICAiSXQgaGFzIGEgdHJhZGluZyBwbGF0Zm9ybSwgYSB0cmFkaW5nIGVuZ2luZSBhbmQgYm90LCBhbmQgYSBtYXJrZXQgIgogICAgImFuYWx5c2lzIHBpcGVsaW5lIGJ1aWx0IGJ5IEJTVE0uIgopCklSUkVMRVZBTlQgPSAoCiAgICAiQVBJcyB3ZXJlIHRlc3RlZC4gSW50ZXJmYWNlcyB3ZXJlIGJ1aWx0LiBBcHBsaWNhdGlvbnMgd2VyZSAiCiAgICAiZGVwbG95ZWQuIFRlc3RzIHdlcmUgcnVuLiBGYWlsdXJlcyB3ZXJlIGludmVzdGlnYXRlZC4iCikKCgpjbGFzcyBUZXJtVGVzdHModW5pdHRlc3QuVGVzdENhc2UpOgogICAgZGVmIHRlc3Rfc2hvd19tZV93b25kZXJzKHNlbGYpOgogICAgICAgIHNlbGYuYXNzZXJ0RXF1YWwocGYua2V5X3Rlcm1zKCJzaG93IG1lIHdvbmRlcnMiKSwgWyJ3b25kZXJzIl0pCgogICAgZGVmIHRlc3RfYnN0bXhfa2VwdF93aG9sZShzZWxmKToKICAgICAgICBzZWxmLmFzc2VydEVxdWFsKHBmLmtleV90ZXJtcygid2hhdCBpcyBCU1RNLVgiKSwgWyJic3RtLXgiXSkKCiAgICBkZWYgdGVzdF9jaGl0Y2hhdF9oYXNfbm9fdGVybXMoc2VsZik6CiAgICAgICAgc2VsZi5hc3NlcnRFcXVhbChwZi5rZXlfdGVybXMoImhvdyBhcmUgeW91IHRvZGF5IiksIFtdKQoKCmNsYXNzIFBhY2tUZXN0cyh1bml0dGVzdC5UZXN0Q2FzZSk6CiAgICBkZWYgdGVzdF9pcnJlbGV2YW50X2NodW5rX2lzX2Ryb3BwZWQoc2VsZik6CiAgICAgICAgZXYgPSBbeyJjb250ZW50IjogSVJSRUxFVkFOVCwgImZpbGVuYW1lIjogIngubWQifV0KICAgICAgICBwYWNrID0gcGYuYnVpbGRfcGFjaygid2hhdCBpcyBCU1RNLVgiLCBldikKICAgICAgICBzZWxmLmFzc2VydEVxdWFsKHBhY2suaXRlbXMsIFtdKQogICAgICAgIHNlbGYuYXNzZXJ0RXF1YWwocGFjay51bm1hdGNoZWQsIFsiYnN0bS14Il0pCgogICAgZGVmIHRlc3RfcmVsZXZhbnRfY2h1bmtfa2VwdF93aXRoX2xhYmVsX2FuZF9leGNlcnB0KHNlbGYpOgogICAgICAgIGV2ID0gW3siY29udGVudCI6IElSUkVMRVZBTlQsICJmaWxlbmFtZSI6ICJ4Lm1kIn0sCiAgICAgICAgICAgICAgeyJjb250ZW50IjogQlNUTVgsICJmaWxlbmFtZSI6ICJic3RteC5tZCJ9XQogICAgICAgIHBhY2sgPSBwZi5idWlsZF9wYWNrKCJ3aGF0IGlzIEJTVE0tWCIsIGV2KQogICAgICAgIHNlbGYuYXNzZXJ0RXF1YWwobGVuKHBhY2suaXRlbXMpLCAxKQogICAgICAgIHNlbGYuYXNzZXJ0RXF1YWwocGFjay5pdGVtc1swXS5sYWJlbCwgImxpYnJhcnk6YnN0bXgubWQiKQogICAgICAgIHNlbGYuYXNzZXJ0SW4oInRyYWRpbmcgdGVjaG5vbG9neSBlY29zeXN0ZW0iLCBwYWNrLml0ZW1zWzBdLnRleHQpCiAgICAgICAgc2VsZi5hc3NlcnRFcXVhbChwYWNrLnVubWF0Y2hlZCwgW10pCgogICAgZGVmIHRlc3RfY3VycmVudF9tZXNzYWdlX2lzX25vdF9ldmlkZW5jZV9mb3JfaXRzZWxmKHNlbGYpOgogICAgICAgIGV4dHJhID0gW3sic291cmNlIjogInNlc3Npb24iLCAibGFiZWwiOiAidGhpcyBzZXNzaW9uIiwKICAgICAgICAgICAgICAgICAgImNvbnRlbnQiOiAic2hvdyBtZSB3b25kZXJzIn1dCiAgICAgICAgcGFjayA9IHBmLmJ1aWxkX3BhY2soInNob3cgbWUgd29uZGVycyIsIFtdLCBleHRyYSkKICAgICAgICBzZWxmLmFzc2VydEVxdWFsKHBhY2suaXRlbXMsIFtdKQoKICAgIGRlZiB0ZXN0X2VhcmxpZXJfZGVmaW5pdGlvbl9jb3VudHMoc2VsZik6CiAgICAgICAgZXh0cmEgPSBbeyJzb3VyY2UiOiAic2Vzc2lvbiIsICJsYWJlbCI6ICJ0aGlzIHNlc3Npb24iLAogICAgICAgICAgICAgICAgICAiY29udGVudCI6ICJ3b25kZXJzIG1lYW5zIHRoZSBzdHJvbmdlc3QgdmVyaWZpZWQgZGlzY292ZXJpZXMifV0KICAgICAgICBwYWNrID0gcGYuYnVpbGRfcGFjaygic2hvdyBtZSB3b25kZXJzIiwgW10sIGV4dHJhKQogICAgICAgIHNlbGYuYXNzZXJ0RXF1YWwobGVuKHBhY2suaXRlbXMpLCAxKQoKICAgIGRlZiB0ZXN0X2RpYWdyYW1fY2hhcmFjdGVyc19yZW1vdmVkX2FuZF9oZWFkaW5nX2Ryb3BwZWQoc2VsZik6CiAgICAgICAgZXYgPSBbCiAgICAgICAgICAgIHsiY29udGVudCI6ICI2LjIgU3BlZWQgb2YgTGlmZSBDb252ZXJzaW9uIDE2IGV2aWRlbmNlIiwKICAgICAgICAgICAgICJmaWxlbmFtZSI6ICJoLm1kIn0sCiAgICAgICAgICAgIHsiY29udGVudCI6ICJFVklERU5DRSBcdTI1MDIgXHUyNWJjIENPTVBBUklTT04gXHUyNTBjXHUyNTAwXHUyNTAwXHUyNTEwIENPTkZJUk0gIgogICAgICAgICAgICAgICAgICAgICAgICAiRVJST1IgXHUyNTE0XHUyNTAwXHUyNTAwXHUyNTE4IHRoZW4gbGVhcm5pbmcgdXBkYXRlcyB0aGUgbW9kZWwgIgogICAgICAgICAgICAgICAgICAgICAgICAiZnJvbSB3aGF0IHRoZSBldmlkZW5jZSBzaG93ZWQgaW4gcHJhY3RpY2UiLAogICAgICAgICAgICAgImZpbGVuYW1lIjogImQubWQifSwKICAgICAgICBdCiAgICAgICAgcGFjayA9IHBmLmJ1aWxkX3BhY2soImV2aWRlbmNlIiwgZXYpCiAgICAgICAgc2VsZi5hc3NlcnRFcXVhbChbaS5sYWJlbCBmb3IgaSBpbiBwYWNrLml0ZW1zXSwgWyJsaWJyYXJ5OmQubWQiXSkKICAgICAgICBzZWxmLmFzc2VydE5vdEluKCJcdTI1MDIiLCBwYWNrLml0ZW1zWzBdLnRleHQpCgogICAgZGVmIHRlc3Rfc25pcHBldF9kb2VzX25vdF9jdXRfbWlkX3dvcmQoc2VsZik6CiAgICAgICAgbG9uZyA9ICgiQWxwaGEgYmV0YS4gIiAqIDYwKSArICJUYXJnZXQgc2VudGVuY2UgaGVyZS4gIiArICgiT21lZ2EuICIgKiA2MCkKICAgICAgICBzID0gcGYuc25pcHBldF9mb3IobG9uZywgWyJ0YXJnZXQiXSkKICAgICAgICBzZWxmLmFzc2VydFRydWUocy5zdGFydHN3aXRoKCJUYXJnZXQiKSkKICAgICAgICBzZWxmLmFzc2VydFRydWUocy5lbmRzd2l0aCgoIi4iLCAiLi4uIikpKQoKCmNsYXNzIFJlcGx5VGVzdHModW5pdHRlc3QuVGVzdENhc2UpOgogICAgZGVmIHRlc3RfdW5rbm93bl9yZXBseV9uYW1lc190ZXJtc19hbmRfc291cmNlcyhzZWxmKToKICAgICAgICBwYWNrID0gcGYuYnVpbGRfcGFjaygic2hvdyBtZSB3b25kZXJzIiwgW10pCiAgICAgICAgciA9IHBmLnVua25vd25fcmVwbHkocGFjaywgWyJrbm93bGVkZ2UgbGlicmFyeSIsICJ0aGlzIHNlc3Npb24iXSkKICAgICAgICBzZWxmLmFzc2VydEluKCJ3b25kZXJzIiwgcikKICAgICAgICBzZWxmLmFzc2VydEluKCJrbm93bGVkZ2UgbGlicmFyeSIsIHIpCiAgICAgICAgc2VsZi5hc3NlcnRJbigibW9kZWw6IiwgcikKCiAgICBkZWYgdGVzdF9leHRyYWN0aXZlX3JlcGx5X2hhc19sYWJlbHNfYW5kX2dhcHMoc2VsZik6CiAgICAgICAgcGFjayA9IHBmLmJ1aWxkX3BhY2soCiAgICAgICAgICAgICJ3aGF0IGlzIGJzdG0teCBhbmQgem9yYmxheCIsCiAgICAgICAgICAgIFt7ImNvbnRlbnQiOiBCU1RNWCwgImZpbGVuYW1lIjogImJzdG14Lm1kIn1dKQogICAgICAgIHIgPSBwZi5leHRyYWN0aXZlX3JlcGx5KHBhY2ssIG5vdGU9Im1vZGVsIHVuYXZhaWxhYmxlIikKICAgICAgICBzZWxmLmFzc2VydEluKCJbbGlicmFyeTpic3RteC5tZF0iLCByKQogICAgICAgIHNlbGYuYXNzZXJ0SW4oInpvcmJsYXgiLCByKQogICAgICAgIHNlbGYuYXNzZXJ0SW4oIm1vZGVsIHVuYXZhaWxhYmxlIiwgcikKCiAgICBkZWYgdGVzdF9ncm91bmRpbmcoc2VsZik6CiAgICAgICAgcGFjayA9IHBmLmJ1aWxkX3BhY2soCiAgICAgICAgICAgICJ3aGF0IGlzIGJzdG0teCIsIFt7ImNvbnRlbnQiOiBCU1RNWCwgImZpbGVuYW1lIjogImIubWQifV0pCiAgICAgICAgZ29vZCA9ICJCU1RNLVggaXMgdGhlIHRyYWRpbmcgdGVjaG5vbG9neSBlY29zeXN0ZW0gd2l0aCBhIHBsYXRmb3JtIGFuZCBlbmdpbmUuIgogICAgICAgIGJhZCA9ICJJdCB3YXMgZGVzaWduZWQgYXMgYSBzdXJnaWNhbCBwYXRjaCBhbmQgbGF1bmNoZWQgaW4gT2N0b2JlciBieSB2b2x1bnRlZXJzLiIKICAgICAgICBzZWxmLmFzc2VydFRydWUocGYuaXNfZ3JvdW5kZWQoZ29vZCwgcGFjaywgIndoYXQgaXMgYnN0bS14IikpCiAgICAgICAgc2VsZi5hc3NlcnRGYWxzZShwZi5pc19ncm91bmRlZChiYWQsIHBhY2ssICJ3aGF0IGlzIGJzdG0teCIpKQoKCmRlZiBtYWtlX2VuZ2luZSgpOgogICAgd2l0aCBwYXRjaCgiY29yZS5pbnRlbGxpZ2VuY2UubW9kZWxfYnJpZGdlLk1vZGVsQnJpZGdlLmNvbm5lY3QiLAogICAgICAgICAgICAgICByZXR1cm5fdmFsdWU9VHJ1ZSksIHBhdGNoKAogICAgICAgICAgICAiY29yZS5pbnRlbGxpZ2VuY2UubW9kZWxfYnJpZGdlLk1vZGVsQnJpZGdlLnNldF9zcGVha2VyIiwKICAgICAgICAgICAgcmV0dXJuX3ZhbHVlPU5vbmUpOgogICAgICAgIGZyb20gcnVudGltZS5jb252ZXJzYXRpb24uZW5naW5lIGltcG9ydCBDb252ZXJzYXRpb25FbmdpbmUKICAgICAgICByZXR1cm4gQ29udmVyc2F0aW9uRW5naW5lKHNwZWFrZXJfbmFtZT0iVG9kZCIsIGlzX3RvZGQ9VHJ1ZSkKCgpkZWYgc3R1Yl9jb2duaXRpb24oZW5nLCBsaWJyYXJ5PU5vbmUpOgogICAgZW5nLm9yY2hlc3RyYXRvciA9IE1hZ2ljTW9jaygpCiAgICBlbmcub3JjaGVzdHJhdG9yLmN5Y2xlLnJldHVybl92YWx1ZSA9IHsKICAgICAgICAid29ya3NwYWNlIjogeyJldmlkZW5jZSI6IFtdLCAiY29uZmlkZW5jZSI6IDAuNX0sCiAgICAgICAgImxpYnJhcnlfZXZpZGVuY2UiOiBsaWJyYXJ5IG9yIFtdLAogICAgfQogICAgZW5nLmNvZ25pdGl2ZV9icm9hZGNhc3QgPSBNYWdpY01vY2soKQogICAgZW5nLmNvZ25pdGl2ZV9icm9hZGNhc3QuYnJvYWRjYXN0LnJldHVybl92YWx1ZSA9IHt9CiAgICBlbmcuYnVpbGRfbW9kZWxfcHJvbXB0ID0gTWFnaWNNb2NrKHJldHVybl92YWx1ZT0iUFJPTVBUIikKCgpjbGFzcyBFbmdpbmVQcmVjaXNpb25UZXN0cyh1bml0dGVzdC5UZXN0Q2FzZSk6CiAgICBkZWYgdGVzdF91bmtub3duX3Rlcm1fbmV2ZXJfcmVhY2hlc19tb2RlbChzZWxmKToKICAgICAgICBlbmcgPSBtYWtlX2VuZ2luZSgpCiAgICAgICAgc3R1Yl9jb2duaXRpb24oZW5nKQogICAgICAgIGVuZy5fcHJlY2lzaW9uX2V4dHJhX3NvdXJjZXMgPSBsYW1iZGE6IFtdCiAgICAgICAgZW5nLm1vZGVsX2JyaWRnZSA9IE1hZ2ljTW9jaygpCiAgICAgICAgb3V0ID0gZW5nLmNvZ25pdGl2ZV9yZXNwb25zZSgic2hvdyBtZSB3b25kZXJzIikKICAgICAgICBlbmcubW9kZWxfYnJpZGdlLmdlbmVyYXRlLmFzc2VydF9ub3RfY2FsbGVkKCkKICAgICAgICBzZWxmLmFzc2VydEluKCJub3RoaW5nIHJlY29yZGVkIiwgb3V0KQogICAgICAgIHNlbGYuYXNzZXJ0SW4oIndvbmRlcnMiLCBvdXQpCgogICAgZGVmIHRlc3RfbW9kZWxfZmFpbHVyZV9pc19ub3Rfc2hvd25fYXNfYW5fYW5zd2VyKHNlbGYpOgogICAgICAgIGVuZyA9IG1ha2VfZW5naW5lKCkKICAgICAgICBzdHViX2NvZ25pdGlvbihlbmcpCiAgICAgICAgZW5nLl9wcmVjaXNpb25fZXh0cmFfc291cmNlcyA9IGxhbWJkYTogW10KICAgICAgICBlbmcubW9kZWxfYnJpZGdlID0gTWFnaWNNb2NrKCkKICAgICAgICBlbmcubW9kZWxfYnJpZGdlLmdlbmVyYXRlLnJldHVybl92YWx1ZSA9IHsKICAgICAgICAgICAgInJlc3BvbnNlIjogIkxvY2FsIG1vZGVsIGluZmVyZW5jZSB0aW1lZCBvdXQgYWZ0ZXIgMjQwcyIsCiAgICAgICAgICAgICJzdWNjZXNzIjogRmFsc2V9CiAgICAgICAgb3V0ID0gZW5nLmNvZ25pdGl2ZV9yZXNwb25zZSgiaG93IGFyZSB5b3UgdG9kYXkiKQogICAgICAgIHNlbGYuYXNzZXJ0Tm90SW4oImluZmVyZW5jZSB0aW1lZCBvdXQgYWZ0ZXIgMjQwcyAoIiwgb3V0KQogICAgICAgIHNlbGYuYXNzZXJ0SW4oImRpZCBub3QgYW5zd2VyIiwgb3V0KQoKICAgIGRlZiB0ZXN0X21vZGVsX2ZhaWx1cmVfd2l0aF9ldmlkZW5jZV9hbnN3ZXJzX2Zyb21fc291cmNlcyhzZWxmKToKICAgICAgICBlbmcgPSBtYWtlX2VuZ2luZSgpCiAgICAgICAgc3R1Yl9jb2duaXRpb24oZW5nLCBsaWJyYXJ5PVt7ImNvbnRlbnQiOiBCU1RNWCwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAiZmlsZW5hbWUiOiAiYnN0bXgubWQifV0pCiAgICAgICAgZW5nLl9wcmVjaXNpb25fZXh0cmFfc291cmNlcyA9IGxhbWJkYTogW10KICAgICAgICBlbmcubW9kZWxfYnJpZGdlID0gTWFnaWNNb2NrKCkKICAgICAgICBlbmcubW9kZWxfYnJpZGdlLmdlbmVyYXRlLnJldHVybl92YWx1ZSA9IHsKICAgICAgICAgICAgInJlc3BvbnNlIjogInRpbWVkIG91dCIsICJzdWNjZXNzIjogRmFsc2V9CiAgICAgICAgb3V0ID0gZW5nLmNvZ25pdGl2ZV9yZXNwb25zZSgid2hhdCBpcyBic3RtLXgiKQogICAgICAgIHNlbGYuYXNzZXJ0SW4oIkZyb20gbXkgc291cmNlcyIsIG91dCkKICAgICAgICBzZWxmLmFzc2VydEluKCJsaWJyYXJ5OmJzdG14Lm1kIiwgb3V0KQoKICAgIGRlZiB0ZXN0X3VuZ3JvdW5kZWRfbW9kZWxfYW5zd2VyX2lzX3JlcGxhY2VkKHNlbGYpOgogICAgICAgIGVuZyA9IG1ha2VfZW5naW5lKCkKICAgICAgICBzdHViX2NvZ25pdGlvbihlbmcsIGxpYnJhcnk9W3siY29udGVudCI6IEJTVE1YLAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICJmaWxlbmFtZSI6ICJic3RteC5tZCJ9XSkKICAgICAgICBlbmcuX3ByZWNpc2lvbl9leHRyYV9zb3VyY2VzID0gbGFtYmRhOiBbXQogICAgICAgIGVuZy5tb2RlbF9icmlkZ2UgPSBNYWdpY01vY2soKQogICAgICAgIGVuZy5tb2RlbF9icmlkZ2UuZ2VuZXJhdGUucmV0dXJuX3ZhbHVlID0gewogICAgICAgICAgICAicmVzcG9uc2UiOiAiSXQgd2FzIGRlc2lnbmVkIGFzIGEgc3VyZ2ljYWwgcGF0Y2ggbGF1bmNoZWQgaW4gIgogICAgICAgICAgICAgICAgICAgICAgICAiT2N0b2JlciBieSB2b2x1bnRlZXJzLiIsICJzdWNjZXNzIjogVHJ1ZX0KICAgICAgICBvdXQgPSBlbmcuY29nbml0aXZlX3Jlc3BvbnNlKCJ3aGF0IGlzIGJzdG0teCIpCiAgICAgICAgc2VsZi5hc3NlcnRJbigiRnJvbSBteSBzb3VyY2VzIiwgb3V0KQogICAgICAgIHNlbGYuYXNzZXJ0Tm90SW4oInN1cmdpY2FsIiwgb3V0KQoKICAgIGRlZiB0ZXN0X2dyb3VuZGVkX21vZGVsX2Fuc3dlcl9rZXB0X3dpdGhfc291cmNlc19saW5lKHNlbGYpOgogICAgICAgIGVuZyA9IG1ha2VfZW5naW5lKCkKICAgICAgICBzdHViX2NvZ25pdGlvbihlbmcsIGxpYnJhcnk9W3siY29udGVudCI6IEJTVE1YLAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICJmaWxlbmFtZSI6ICJic3RteC5tZCJ9XSkKICAgICAgICBlbmcuX3ByZWNpc2lvbl9leHRyYV9zb3VyY2VzID0gbGFtYmRhOiBbXQogICAgICAgIGVuZy5tb2RlbF9icmlkZ2UgPSBNYWdpY01vY2soKQogICAgICAgIGVuZy5tb2RlbF9icmlkZ2UuZ2VuZXJhdGUucmV0dXJuX3ZhbHVlID0gewogICAgICAgICAgICAicmVzcG9uc2UiOiAiQlNUTS1YIGlzIHRoZSB0cmFkaW5nIHRlY2hub2xvZ3kgZWNvc3lzdGVtIHdpdGggIgogICAgICAgICAgICAgICAgICAgICAgICAiYSBwbGF0Zm9ybSBhbmQgZW5naW5lLiIsICJzdWNjZXNzIjogVHJ1ZX0KICAgICAgICBvdXQgPSBlbmcuY29nbml0aXZlX3Jlc3BvbnNlKCJ3aGF0IGlzIGJzdG0teCIpCiAgICAgICAgc2VsZi5hc3NlcnRJbigidHJhZGluZyB0ZWNobm9sb2d5IGVjb3N5c3RlbSIsIG91dCkKICAgICAgICBzZWxmLmFzc2VydEluKCJTb3VyY2VzOiBsaWJyYXJ5OmJzdG14Lm1kIiwgb3V0KQoKICAgIGRlZiB0ZXN0X21vZGVsX3ByZWZpeF9ieXBhc3Nlc19nYXRlX2FuZF9pc19sYWJlbGxlZChzZWxmKToKICAgICAgICBlbmcgPSBtYWtlX2VuZ2luZSgpCiAgICAgICAgc3R1Yl9jb2duaXRpb24oZW5nKQogICAgICAgIGVuZy5fcHJlY2lzaW9uX2V4dHJhX3NvdXJjZXMgPSBsYW1iZGE6IFtdCiAgICAgICAgZW5nLm1vZGVsX2JyaWRnZSA9IE1hZ2ljTW9jaygpCiAgICAgICAgZW5nLm1vZGVsX2JyaWRnZS5nZW5lcmF0ZS5yZXR1cm5fdmFsdWUgPSB7CiAgICAgICAgICAgICJyZXNwb25zZSI6ICJQaG90b3N5bnRoZXNpcyB0dXJucyBsaWdodCBpbnRvIHN1Z2FyLiIsCiAgICAgICAgICAgICJzdWNjZXNzIjogVHJ1ZX0KICAgICAgICBvdXQgPSBlbmcuYW5zd2VyKCJtb2RlbDogZXhwbGFpbiBwaG90b3N5bnRoZXNpcyIpCiAgICAgICAgc2VsZi5hc3NlcnRJbigidW52ZXJpZmllZCIsIG91dCkKICAgICAgICBzZWxmLmFzc2VydEluKCJQaG90b3N5bnRoZXNpcyIsIG91dCkKCgppZiBfX25hbWVfXyA9PSAiX19tYWluX18iOgogICAgdW5pdHRlc3QubWFpbigpCg=='}

ENGINE = "runtime/conversation/engine.py"

EDITS = [
 # ---- 1. helper methods ----
 (ENGINE,
  """    def _answer_department(self, number: str):
""",
  """    def _precision_extra_sources(self):
        \"\"\"Todd-visible sources searched besides the library.\"\"\"
        out = []

        if self._speaker_is_todd():

            try:
                from core.identity.todd_profile import ToddProfile
                for _i in ToddProfile().recent_ideas(limit=50):
                    _c = (_i.get("content") or "").strip()
                    if _c:
                        out.append({
                            "source": "profile",
                            "label": "profile:idea",
                            "content": _c,
                        })
            except Exception as _exc:
                import sys as _s
                print(f"[precision] profile source failed: {_exc}",
                      file=_s.stderr)

            try:
                from core.identity.identity_journal import (
                    IdentityJournal
                )
                for _e in IdentityJournal()._read():
                    if _e.get("kind") != "session":
                        out.append({
                            "source": "journal",
                            "label": f"journal#{_e.get('seq')}",
                            "content": _e.get("text", ""),
                        })
            except Exception as _exc:
                import sys as _s
                print(f"[precision] journal source failed: {_exc}",
                      file=_s.stderr)

        for _m in list(getattr(self, "history", []))[-10:]:
            out.append({
                "source": "session",
                "label": "this session",
                "content": str(_m),
            })

        return out

    def _precision_searched(self):
        _s = ["knowledge library"]
        if self._speaker_is_todd():
            _s += ["your recorded ideas", "my identity journal"]
        _s.append("this session")
        return _s

    def _answer_department(self, number: str):
""",
  "def _precision_extra_sources"),

 # ---- 2. relevant RELATED only ----
 (ENGINE,
  """            related = [
                h.get("content", "")[:200]
                for h in library_hits
                if isinstance(h, dict) and h.get("content")
            ]
""",
  """            from core.precision import evidence_first as _pf
            _rp = _pf.build_pack(term, [
                h for h in library_hits if isinstance(h, dict)
            ])
            related = [i.text for i in _rp.items]
""",
  "_rp = _pf.build_pack(term"),

 # ---- 3. gate before the model call ----
 (ENGINE,
  """        model_prompt = self.build_model_prompt(
""",
  """        from core.precision import evidence_first as _pf

        _bypass = getattr(self, "_precision_bypass", False)

        _pack = _pf.build_pack(
            message,
            real_workspace["evidence"],
            self._precision_extra_sources(),
        )

        if _pack.terms and not _pack.items and not _bypass:
            return _pf.unknown_reply(
                _pack, self._precision_searched()
            )

        _use_pack = bool(_pack.items) and not _bypass

        model_prompt = self.build_model_prompt(
""",
  "_use_pack = bool(_pack.items)"),

 # ---- 4. failure / grounding handling after the model call ----
 (ENGINE,
  """        response = model_result
""",
  """        response = model_result

        _ok = (
            model_response_raw.get("success", True)
            if isinstance(model_response_raw, dict)
            else True
        )
        _why = ""

        if not _ok:
            response = ""
            _why = str(model_response_raw.get("response", ""))

        elif response and _use_pack and not _pf.is_grounded(
            response, _pack, message
        ):
            response = ""
            _why = "the model answer was not supported by my sources"

        if not response and _use_pack:
            return _pf.extractive_reply(_pack, note=_why)

        if not response and not _ok:
            return _pf.model_down_reply(_why)

        if response and _use_pack:
            response = response + "\\n\\n" + _pf.provenance_line(_pack)
""",
  "_pf.model_down_reply(_why)"),

 # ---- 5. explicit model: route ----
 (ENGINE,
  """        # --------------------------------
        # IDENTITY JOURNAL -- TODD-ONLY ENTRIES
""",
  """        # --------------------------------
        # EXPLICIT UNVERIFIED MODEL ANSWER
        # --------------------------------

        if text.startswith("model:"):

            _q = message.strip()[len("model:"):].strip()

            if not _q:
                return "Nothing after model: -- ask the question."

            self._precision_bypass = True
            try:
                _out = self.cognitive_response(_q)
            finally:
                self._precision_bypass = False

            return (
                "[unverified local-model answer -- not checked "
                "against my sources]\\n" + str(_out)
            )

        # --------------------------------
        # IDENTITY JOURNAL -- TODD-ONLY ENTRIES
""",
  "EXPLICIT UNVERIFIED MODEL ANSWER"),
]


def fail(msg):
    print("ABORT:", msg)
    sys.exit(1)


if not os.path.exists("run_digital_todd.py"):
    fail("run from the digital-todd-genesis repo root")
if "IDENTITY JOURNAL -- TODD-ONLY ENTRIES" not in open(
        ENGINE, encoding="utf-8").read():
    fail("patch 037 must be applied first")

pending = []
for path, old, new, marker in EDITS:
    src = open(path, encoding="utf-8").read()
    if marker in src:
        print("SKIP (already applied):", marker[:40])
        continue
    if src.count(old) != 1:
        fail("anchor not found exactly once in %s: %r" % (path, old[:70]))
    pending.append((path, old, new))

if pending and not os.path.exists(ENGINE + ".040.bak"):
    shutil.copy2(ENGINE, ENGINE + ".040.bak")

for path, old, new in pending:
    cur = open(path, encoding="utf-8").read()
    open(path, "w", encoding="utf-8").write(cur.replace(old, new, 1))
    print("EDIT:", path, "|", new.strip().splitlines()[0][:50])

for path, b64 in NEW_FILES.items():
    data = base64.b64decode(b64)
    if os.path.exists(path) and open(path, "rb").read() == data:
        print("SKIP (identical):", path)
        continue
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(data)
    print("WRITE:", path)

py_compile.compile(ENGINE, doraise=True)
py_compile.compile("core/precision/evidence_first.py", doraise=True)
print("COMPILE: ok")

r = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests",
     "-p", "test_*.py"], capture_output=True, text=True)
tail = (r.stderr or r.stdout).strip().splitlines()[-4:]
print("TESTS:", " | ".join(tail))
if r.returncode != 0:
    print("TESTS FAILED -- restore: cp %s.040.bak %s" % (ENGINE, ENGINE))
    sys.exit(2)
print("PATCH 040 OK")
