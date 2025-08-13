class RetailStores:
    def __init__(
        self,
        id = int,
        ceco = int,
        store_name = str,
        commercial_zone = str

    ):
        self.id = id
        self.ceco = ceco 
        self.store_name = store_name
        self.commercial_zone = commercial_zone
    
    def insert_query(self):
        return f"""
            SELECT get_or_create_retail_store(
                {self.ceco}, '{self.store_name}', '{self.commercial_zone}'
            )AS id;
        """