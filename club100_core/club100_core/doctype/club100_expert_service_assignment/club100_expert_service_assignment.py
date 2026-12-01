import frappe
from frappe.model.document import Document
import hashlib
import json

class Club100ExpertServiceAssignment(Document):
    def before_validate(self):
        self.assignment_key = hashlib.sha256(json.dumps([self.expert_service,self.trainer]).encode()).hexdigest()
    def validate(self):
        if self.enabled:
            trainer = frappe.get_doc('Club100 Trainer', self.trainer)
            if trainer.status != 'Active' or not trainer.can_deliver_online:
                frappe.throw('Select an active online trainer.')
        old = self.get_doc_before_save()
        if old and (old.expert_service != self.expert_service or old.trainer != self.trainer):
            frappe.throw('Service and trainer cannot change after creation.')
