import csv
import io
import json
from safety.path_policy import MAX_FILE_BYTES


class FileReader:
    def __init__(self, policy):
        self.policy = policy

    def read_text_file(self, path):
        checked = self.policy.check(path)
        with checked.open('rb') as stream:
            data = stream.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise ValueError('File exceeds 1 MiB limit.')
        if b'\x00' in data:
            raise ValueError('Binary files are unsupported; use UTF-8 text.')
        return data.decode('utf-8-sig', errors='strict')

    def read_json_file(self, path):
        return json.loads(self.read_text_file(path))

    def read_csv_file(self, path):
        rows = list(csv.DictReader(io.StringIO(self.read_text_file(path))))
        if len(rows) > 5000:
            raise ValueError('CSV exceeds 5000-row budget.')
        return rows
