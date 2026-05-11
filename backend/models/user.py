from flask_login import UserMixin
from bson import ObjectId

class User(UserMixin):
    def __init__(self, user_data):
        self.id = str(user_data['_id'])
        self.email = user_data['email']
        self.name = user_data['name']
        self.role = user_data.get('role', 'admin')

    @staticmethod
    def get_by_id(user_id):
        from app import mongo
        try:
            user_data = mongo.db.users.find_one({'_id': ObjectId(user_id)})
            if user_data:
                return User(user_data)
        except:
            pass
        return None

    @staticmethod
    def get_by_email(email):
        from app import mongo
        return mongo.db.users.find_one({'email': email})

    def is_super_admin(self):
        return self.role == 'super_admin'
