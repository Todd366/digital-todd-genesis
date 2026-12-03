"""
core/conversation/memory_typing.py -- "remember that <x>": fact, task or preference (B41).
A request such as "create profiles of other people" is a task, not a fact about the world.
"""
import re

_TASK = re.compile(
    r"^(?:please\s+)?(?:create|build|make|add|write|fix|implement|develop|design|set up|plan|"
    r"remind me|do|go|start|stop|continue|check|find|learn|let'?s|we (?:should|need|must|have to)|"
    r"you (?:should|must|need to|have to)|i want you to)\b")
_PREF = re.compile(
    r"^(?:i (?:like|love|prefer|hate|dislike|enjoy)\b|always\b|never\b|please always\b|"
    r"don'?t\b|do not\b)")


def classify(text):
    t = " ".join(str(text or "").lower().split())
    if _PREF.match(t):
        return "preference"
    if _TASK.match(t):
        return "task"
    return "fact"
