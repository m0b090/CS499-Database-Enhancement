# Example Python Code to Insert a Document 

from pymongo import MongoClient 
from bson.objectid import ObjectId 

class AnimalShelter(object): 
    """ CRUD operations for Animal collection in MongoDB """ 

    def __init__(self): 
        # Initializing the MongoClient. This helps to access the MongoDB 
        # databases and collections. This is hard-wired to use the aac 
        # database, the animals collection, and the aac user. 
        # 
        # You must edit the password below for your environment. 
        # 
        # Connection Variables 
        # 
        USER = 'aacuser' 
        PASS = 'StrongPassword' 
        HOST = 'localhost' 
        PORT = 27017 
        DB = 'aac' 
        COL = 'animals' 
        # 
        # Initialize Connection 
        # 
        self.client = MongoClient('mongodb://%s:%s@%s:%d' % (USER,PASS,HOST,PORT)) 
        self.database = self.client['%s' % (DB)] 
        self.collection = self.database['%s' % (COL)] 

    # Create a method to return the next available record number for use in the create method
            
    # Complete this create method to implement the C in CRUD. 
    def create(self, data):
        try:
            if data is None or not isinstance(data, dict) or len(data) == 0:
                return False
            
            result = self.collection.insert_one(data)
            return result.acknowledged
        
        except Exception as e:
            return False
        
    def read(self, query): 
        try: 
            if query is None:
                return []
            
            if not isinstance(query, dict):
                return []
            
            cursor = self.collection.find(query)
            return list(cursor)
        
        except Exception as e:
            return []
    
    # Update
    
    def update(self, query, new_values, many=False):
        try:
            if query is None or not isinstance(new_values, dict):
                return 0
            if new_values is None or not isinstance(new_values, dict):
                return 0
            
            if many:
                result = self.collection.update_many(query, new_values)
            else: 
                result = self.collection.update_one(query, new_values)
                
            return result.modified_count
        
        except Exception:
            return 0
        
    # Delete
    
    def delete(self, query, many=False):
        try:
            if query is None or not isinstance(query, dict):
                return 0
            
            if many:
                result = self.collection.delete_many(query)
            else:
                result = self.collection.delete_one(query)
                
            return result.deleted_count
        
        except Exception:
            return 0