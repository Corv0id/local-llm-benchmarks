"""Multifile task: an event bus with priority, tokens, wildcard handlers and a handlers module."""

CATEGORY = 'multifile'

PROMPT = (
    'Make all tests in test_eventbus.py pass. Rework bus.py and handlers.py. Handlers are '
    'called as handler(event, payload). EventBus must support: subscribe(event, handler,'
    ' priority=0) returning a unique token; unsubscribe raising KeyError for an unknown token;'
    ' publish(event, payload) calling handlers for that event together with "*" handlers,'
    ' ordered by priority descending then by subscription order, and returning the list of '
    'return values. A handler that raises must not stop the others: it contributes no return '
    'value and (event, handler.__name__, exc) is appended to bus.errors. In handlers.py '
    'implement register_audit (subscribes "*" with priority -10, appends (event, payload) to '
    'log) and register_mailer (subscribes "user.created", appends the string welcome plus the '
    "payload's email to outbox and returns that string). Do not edit test files. Run"
    ' `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'bus.py': r'''
class EventBus:
    def __init__(self):
        self._handlers = []

    def subscribe(self, event, handler):
        self._handlers.append((event, handler))

    def publish(self, event, payload):
        results = []
        for ev, handler in self._handlers:
            if ev == event:
                results.append(handler(payload))
        return results
''',
    'handlers.py': r'''
def register_audit(bus, log):
    raise NotImplementedError


def register_mailer(bus, outbox):
    raise NotImplementedError
''',
    'test_eventbus.py': r'''
import unittest
from bus import EventBus
from handlers import register_audit, register_mailer


class T(unittest.TestCase):
    def setUp(self):
        self.bus = EventBus()
        self.bus.errors = []

    def test_priority_order(self):
        self.bus.subscribe("e", lambda e, p: "low", priority=0)
        self.bus.subscribe("e", lambda e, p: "high", priority=5)
        self.assertEqual(self.bus.publish("e", None), ["high", "low"])

    def test_tie_keeps_subscription_order(self):
        def first(event, payload):
            return 1
        def second(event, payload):
            return 2
        self.bus.subscribe("e", first, priority=3)
        self.bus.subscribe("e", second, priority=3)
        self.assertEqual(self.bus.publish("e", None), [1, 2])

    def test_wildcard_handlers_called(self):
        calls = []
        self.bus.subscribe("*", lambda e, p: calls.append("all"))
        self.bus.subscribe("e", lambda e, p: calls.append("specific"))
        self.bus.publish("e", None)
        self.bus.publish("other", None)
        self.assertEqual(calls, ["all", "specific", "all"])

    def test_unsubscribe(self):
        token = self.bus.subscribe("e", lambda e, p: "x")
        self.assertEqual(self.bus.publish("e", None), ["x"])
        self.bus.unsubscribe(token)
        self.assertEqual(self.bus.publish("e", None), [])

    def test_unsubscribe_unknown_token_raises_keyerror(self):
        with self.assertRaises(KeyError):
            self.bus.unsubscribe("nope")

    def test_errors_are_collected(self):
        def boom(event, payload):
            raise RuntimeError("boom")
        self.bus.subscribe("e", boom, priority=10)
        self.bus.subscribe("e", lambda e, p: "ok")
        results = self.bus.publish("e", None)
        self.assertEqual(results, ["ok"])
        self.assertEqual(len(self.bus.errors), 1)
        event, name, exc = self.bus.errors[0]
        self.assertEqual((event, name), ("e", "boom"))
        self.assertIsInstance(exc, RuntimeError)

    def test_audit_and_mailer_integration(self):
        bus = EventBus()
        log = []
        outbox = []
        register_audit(bus, log)
        register_mailer(bus, outbox)
        payload = {"email": "a@b.co"}
        results = bus.publish("user.created", payload)
        self.assertEqual(outbox, ["welcome a@b.co"])
        self.assertEqual(log, [("user.created", payload)])
        # mailer (priority 0) runs before audit (priority -10)
        self.assertEqual(results, ["welcome a@b.co", None])
        self.assertEqual(bus.errors, [])


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'bus.py': r'''
class EventBus:
    def __init__(self):
        self.errors = []
        self._subscriptions = []  # list of (event, priority, order, handler)
        self._next_order = 0

    def subscribe(self, event, handler, priority=0):
        token = ("sub", self._next_order)
        self._next_order += 1
        self._subscriptions.append((event, priority, token, handler))
        return token

    def unsubscribe(self, token):
        for i, sub in enumerate(self._subscriptions):
            if sub[2] == token:
                del self._subscriptions[i]
                return
        raise KeyError(token)

    def publish(self, event, payload):
        active = [s for s in self._subscriptions if s[0] in (event, "*")]
        active.sort(key=lambda s: -s[1])  # priority descending; sort is stable
        results = []
        for ev, priority, order, handler in active:
            try:
                results.append(handler(event, payload))
            except Exception as exc:
                self.errors.append((event, handler.__name__, exc))
        return results
''',
    'handlers.py': r'''
def register_audit(bus, log):
    def audit(event, payload):
        log.append((event, payload))
    return bus.subscribe("*", audit, priority=-10)


def register_mailer(bus, outbox):
    def mailer(event, payload):
        message = f"welcome {payload['email']}"
        outbox.append(message)
        return message
    return bus.subscribe("user.created", mailer)
''',
}