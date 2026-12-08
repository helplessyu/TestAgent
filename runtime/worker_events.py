"""Tail worker JSONL without competing with communicate() for a pipe."""
import codecs
import json
import os
import tempfile


class WorkerEvents:
    def __init__(self, callback):
        self.callback = callback
        self.writer = tempfile.NamedTemporaryFile(mode='w+b')
        try:
            self.reader = open(self.writer.name, 'rb', opener=lambda path, flags:
                               os.open(path, flags | getattr(os, 'O_TEMPORARY', 0)))
        except BaseException:
            self.writer.close()
            raise
        self.decoder = codecs.getincrementaldecoder('utf-8')('replace')
        self.parts, self.pending = [], ''

    def _event(self, line):
        try:
            value = json.loads(line)
        except ValueError:
            return  # The original full-output validator still rejects malformed events.
        if isinstance(value, dict):
            self.callback(value)

    def poll(self):
        text = self.decoder.decode(self.reader.read())
        self.parts.append(text)
        lines = (self.pending + text).split('\n')
        self.pending = lines.pop()
        for line in lines:
            self._event(line)

    def finish(self):
        self.poll()
        tail = self.decoder.decode(b'', final=True)
        self.parts.append(tail)
        if self.pending or tail:
            self._event(self.pending + tail)
        self.pending = ''
        return ''.join(self.parts)

    def close(self):
        try:
            self.reader.close()
        finally:
            self.writer.close()
