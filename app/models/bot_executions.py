from datetime import datetime

class BotExecution:
    def __init__(
        self,
        bot_id: int,
        total_processed_records : int,
        total_detected_incidents : int,
        executed_at : datetime = datetime.now(),
        execution_id: int = None,
    ):
        self.bot_id = bot_id
        self.total_processed_records = total_processed_records
        self.total_detected_incidents = total_detected_incidents
        self.executed_at = executed_at
        self.execution_id = execution_id
    
    def update_bot_last_execution(self):
        return f"""
            UPDATE 
                bots 
            SET 
                last_run = '{self.executed_at}' 
            WHERE 
                id = {self.bot_id};
        """

    def insert_query(self):
        return f"""
            INSERT INTO bot_executions (bot_id, total_processed_records, total_detected_incidents, executed_at)
            VALUES ({self.bot_id}, {self.total_processed_records}, {self.total_detected_incidents}, '{self.executed_at}')
            RETURNING id;
        """