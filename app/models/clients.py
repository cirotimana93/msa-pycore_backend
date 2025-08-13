from datetime import datetime

class Client:
    def __init__(
        self,
        first_name : str,
        last_name : str,
        email : str,
        national_id_type : str,
        national_id : str,
        birthday : datetime,
        calimaco_user : int = None,
        mvt_id : int = None,
        calimaco_status : str = None,

    ):
        self.first_name = first_name
        self.last_name = last_name 
        self.email = email
        self.national_id_type = national_id_type
        self.national_id = national_id
        self.birthday = birthday
        self.calimaco_user = calimaco_user
        self.mvt_id = mvt_id
        self.calimaco_status = calimaco_status
    
    def insert_query(self):
        return f"""
            SELECT upsert_client(
                '{self.first_name}', '{self.last_name}', '{self.email}',
                '{self.national_id_type}', '{self.national_id}', '{datetime.strptime(self.birthday, '%Y-%m-%d').isoformat()}',
                {"NULL" if self.calimaco_user is None else "'"+str(self.calimaco_user)+"'"}, 
                {"NULL" if self.mvt_id is None else "'"+str(self.mvt_id)+"'"},
                {"NULL" if self.calimaco_status is None else "'"+self.calimaco_status+"'"}
            )AS id;
        """