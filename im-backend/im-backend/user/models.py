from django.db import models
from utils import utils_time
from utils.utils_request import return_field
from utils.utils_require import MAX_CHAR_LENGTH, MAX_PASSWD_LENGTH, MAX_PHONE_LENGTH, MAX_USERNAME_LENGTH
from django_cryptography.fields import encrypt
import hashlib

# Create your models here.

class User(models.Model):
    user_id = models.BigAutoField(primary_key=True)
    user_name = models.CharField(max_length=MAX_USERNAME_LENGTH, unique=True)
    password = models.CharField(max_length=MAX_CHAR_LENGTH)   # This is the encoded password, might exceed max passws length!
    created_time = models.FloatField(default = utils_time.get_timestamp)
    email = encrypt(models.CharField(max_length=MAX_CHAR_LENGTH, default=""))
    phone = encrypt(models.CharField(max_length=MAX_PHONE_LENGTH, default="123456"))

    class Meta:
        indexes = [models.Index(fields=['user_name'])]

    def gravatar_url(self):
        # returns the gravatar url
        email_hash = hashlib.md5(self.email.lower().encode('utf-8')).hexdigest()
        return f"https://www.gravatar.com/avatar/{email_hash}?s=200&d=identicon"

    def save(self, *args, **kwargs):
        if not self.email:
            self.email = f'{self.user_name}@example.com'
        super().save(*args, **kwargs)

    def serialize(self):
        return {
            "user_id": self.user_id,
            "username": self.user_name,
            "avatar": self.gravatar_url()
        }

    def __str__(self) -> str:
        return self.user_name

