from datetime import datetime

class Case:
    def __init__(
        self,
        execution_id: int,
        description: str,
        state_id: int,
        capture_date: datetime = datetime.now(),
        case_id: int = None,
    ):
        self.case_id = case_id
        self.execution_id = execution_id
        self.capture_date = capture_date
        self.description = description
        self.state_id = state_id
    
    def insert_query(self):
        return f"""
            INSERT INTO cases (execution_id, capture_date, description, state_id)
            VALUES ({self.execution_id}, '{self.capture_date}', '{self.description}', {self.state_id})
            RETURNING id;
        """