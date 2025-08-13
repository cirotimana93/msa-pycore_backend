import json
class CaseIncident:
    def __init__(
        self,
        case_id: int,
        data_json,
        client_id: int,
        channel_id: int,
        incident_id: int = None,
    ):
        self.case_id = case_id
        self.data_json = data_json
        self.client_id = client_id
        self.channel_id = channel_id
        self.incident_id = incident_id

    def insert_query(self):
        return f"""
            INSERT INTO case_incident (case_id, data_json, client_id, channel_id)
            VALUES ({self.case_id}, '{json.dumps(self.data_json).replace("'", '"')}', {self.client_id}, {self.channel_id})
            RETURNING id;
        """