from datetime import datetime

class RetailCashFlowReport:
    def __init__(
        self,
        id = int,
        store_id = int,
        report_date = datetime,
        supervisor = str,
        cash_closing = float,
        petty_cash = float,
        minimum_deposit = float,
        pending_web_withdrawal = float,
        pending_payment = float,
        pending_payment_aterax = float,
        balance = float,
        store_action = str
    ):
        self.id = id
        self.store_id = store_id
        self.report_date = report_date
        self.supervisor = supervisor
        self.cash_closing = cash_closing
        self.petty_cash = petty_cash
        self.minimum_deposit = minimum_deposit
        self.pending_web_withdrawal = pending_web_withdrawal
        self.pending_payment = pending_payment
        self.pending_payment_aterax = pending_payment_aterax
        self.balance = balance
        self.store_action = store_action

    
    def insert_query(self):
        return f"""
            SELECT public.insert_cash_flow_report_if_not_exists(
                {self.store_id},
                '{self.report_date}',
                '{self.supervisor}',
                {self.cash_closing},
                {self.petty_cash},
                {self.minimum_deposit},
                {self.pending_web_withdrawal},
                {self.pending_payment},
                {self.pending_payment_aterax},
                {self.balance},
                '{self.store_action}'
            )AS id;
        """