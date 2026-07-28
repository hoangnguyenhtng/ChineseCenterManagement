import json
from django.core.serializers.json import DjangoJSONEncoder
from django.forms.models import model_to_dict
from .models import log_action

class AuditMixin:
    """
    Mixin to automatically log model changes.
    Requires `audit_user` and `audit_request` to be set on the instance before saving/deleting if tracking is needed.
    """
    
    def get_audit_data(self):
        data = model_to_dict(self)
        # Convert non-serializable objects (like datetime) to string
        return json.loads(json.dumps(data, cls=DjangoJSONEncoder))
        
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        old_data = None
        
        if not is_new:
            try:
                old_instance = type(self).objects.get(pk=self.pk)
                old_data = old_instance.get_audit_data()
            except type(self).DoesNotExist:
                pass
                
        super().save(*args, **kwargs)
        
        new_data = self.get_audit_data()
        
        user = getattr(self, 'audit_user', None)
        request = getattr(self, 'audit_request', None)
        reason = getattr(self, 'audit_reason', '')
        
        action = 'CREATE' if is_new else 'UPDATE'
        
        # Only log update if data actually changed
        if action == 'UPDATE' and old_data == new_data:
            return
            
        log_action(
            user=user,
            action=action,
            model_name=self._meta.verbose_name,
            object_id=self.pk,
            object_repr=str(self),
            old_data=old_data,
            new_data=new_data,
            reason=reason,
            request=request
        )
        
    def delete(self, *args, **kwargs):
        old_data = self.get_audit_data()
        
        user = getattr(self, 'audit_user', None)
        request = getattr(self, 'audit_request', None)
        reason = getattr(self, 'audit_reason', '')
        
        log_action(
            user=user,
            action='DELETE',
            model_name=self._meta.verbose_name,
            object_id=self.pk,
            object_repr=str(self),
            old_data=old_data,
            new_data=None,
            reason=reason,
            request=request
        )
        
        super().delete(*args, **kwargs)
