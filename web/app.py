from flask import Flask, request, jsonify
from flask_restful import Api, Resource
from pymongo import MongoClient
import bcrypt
import spacy

nlp = spacy.load('en_core_web_sm')

app = Flask(__name__)
api = Api(app)

client = MongoClient('mongodb://db:27017/')
db = client.SimilarityDatabase
users = db['users']

# Authenticate a user


def verifyPw(username, password):
    try:
        user = users.find_one({"Username": username})
        if user and bcrypt.checkpw(password.encode('utf8'), user["Password"]):
            return True
        return False
    except Exception as e:
        print(f"Error in verifyPw: {e}")
        return False

# Get the number of tokens left for a user


def countTokens(username):
    try:
        user = users.find_one({"Username": username})
        return user["Tokens"] if user else 0
    except Exception as e:
        print(f"Error in countTokens: {e}")
        return 0

# Register a new User


class Register(Resource):
    def post(self):
        try:
            # Get the user data
            postedData = request.get_json()
            if not postedData:
                retJson = {
                    'status': 400,
                    'message': 'No data provided'
                }
                return retJson

            # Validate required fields
            if 'Username' not in postedData or 'Password' not in postedData:
                retJson = {
                    'status': 400,
                    'message': 'Missing username or Password'
                }
                return retJson

            username = postedData['Username']
            password = postedData['Password']

            # Validate input
            if not username or not password:
                retJson = {
                    'status': 400,
                    'message': 'Username and Password cannot be empty'
                }
                return retJson

            # check if user already exists
            existingUser = users.find_one({'Username': username})
            if existingUser:
                retJson = {
                    'status': 409,
                    'message': 'User already exists'
                }
                return retJson

            # hash the password
            hashed_pw = bcrypt.hashpw(
                password.encode('utf8'), bcrypt.gensalt())

            # store the new user
            users.insert_one({
                'Username': username,
                'Password': hashed_pw,
                'Tokens': 10
            })

            retJson = {
                'status': 201,
                'message': 'User Registered Successfully'
            }
            return jsonify(retJson)

        except Exception as e:
            print(f"Error in Register: {e}")
            retJson = {
                'status': 500,
                'message': 'Internal server error'
            }
            return jsonify(retJson)
class getUsers(Resource):
    def get(self):
        try:
            # Query all users, exclude sensitive fields
            all_users_cursor = users.find({}, {'_id': 0, 'Password': 0})
            all_users = list(all_users_cursor)

            return jsonify({
                'status': 200,
                'count': len(all_users),
                'users': all_users
            })
        except Exception as e:
            print(f"Error in getUsers: {e}")
            retJson = {
                'status': 500,
                'message': 'Internal server error'
            }
            return jsonify(retJson)

class Detect(Resource):
    def post(self):
        try:
            # Get the user data
            postedData = request.get_json()
            if not postedData:
                retJson = {
                    'status': 400,
                    'message': 'No data provided'
                }
                return retJson

            # Validate required fields
            required_fields = ['Username', 'Password', 'text_one', 'text_two']
            for field in required_fields:
                if field not in postedData:
                    retJson = {
                        'status': 400,
                        'message': f'Missing required field: {field}'
                    }
                    return retJson

            username = postedData['Username']
            password = postedData['Password']
            text_one = postedData['text_one']
            text_two = postedData['text_two']

            # Validate input
            if not username or not password or not text_one or not text_two:
                retJson = {
                    'status': 400,
                    'message': 'All fields must be non-empty'
                }
                return retJson

            # check if user already exists
            existingUser = users.find_one({'Username': username})
            if not existingUser:
                retJson = {
                    'status': 404,
                    'message': 'User does not exist'
                }
                return retJson

            # check if the password is correct
            verification_of_password = verifyPw(username, password)
            if not verification_of_password:
                retJson = {
                    'status': 401,
                    'message': 'Wrong Password'
                }
                return retJson

            num_of_tokens = countTokens(username)
            if num_of_tokens <= 0:
                retJson = {
                    'status': 403,
                    'message': 'Out of Tokens'
                }
                return retJson

            # update token
            users.update_one({'Username': username}, {
                             '$set': {'Tokens': num_of_tokens-1}})

            # compare the two texts
            try:
                doc_one = nlp(text_one)
                doc_two = nlp(text_two)
                similarity = doc_one.similarity(doc_two)

                if similarity > 0.7:
                    retJson = {
                        'status': 200,
                        'message': 'Similarity is above 70%',
                        'similarity_score': round(similarity, 3)
                    }
                    return jsonify(retJson)
                else:
                    retJson = {
                        'status': 200,
                        'message': 'Similarity is below 70%',
                        'similarity_score': round(similarity, 3)
                    }
                    return jsonify(retJson)
            except Exception as e:
                print(f"Error in text similarity: {e}")
                retJson = {
                    'status': 500,
                    'message': 'Error processing text similarity'
                }
                return jsonify(retJson)

        except Exception as e:
            print(f"Error in Detect: {e}")
            retJson = {
                'status': 500,
                'message': 'Internal server error'
            }
            return jsonify(retJson)


class Refill(Resource):
    def post(self):
        try:
            postedData = request.get_json()
            if not postedData:
                retJson = {
                    'status': 400,
                    'message': 'No data provided'
                }
                return retJson

            required_fields = ['Username', 'admin_pw', 'Amount']
            for field in required_fields:
                if field not in postedData:
                    retJson = {
                        'status': 400,
                        'message': f'Missing required field: {field}'
                    }
                    return retJson

            username = postedData['Username']
            admin_pw = postedData['admin_pw']
            refill_amount = postedData['Amount']
            
            correct_pw = "Iamtheadmin"
            if admin_pw != correct_pw:
                retJson = {
                    'status': 304,
                    'message': 'Wrong admin password'
                }
                return retJson

            if not username or not admin_pw or not refill_amount:
                retJson = {
                    'status': 400,
                    'message': 'Username and Amount are required'
                }
                return retJson

            # check if user exists
            existingUser = users.find_one({'Username': username})
            if not existingUser:
                retJson = {
                    'status': 404,
                    'message': 'User does not exist'
                }
                return retJson

            # check if amount is a positive number
            refill_amount = int(refill_amount)
            if refill_amount <= 0:
                retJson = {
                    'status': 400,
                    'message': 'Amount must be greater than 0'
                }
                return retJson

            # update the user's tokens
            current_tokens = countTokens(username)
            updated_tokens = users.update_one({'Username': username}, {
                '$set': {'Tokens': current_tokens + refill_amount}
            })
            retJson = {
                'status': 200,
                'message': 'Tokens refilled successfully',
                'new_balance': current_tokens + refill_amount
            }
            return retJson
        except Exception as e:
            print(f"Error in Refill: {e}")
            retJson = {
                'status': 500,
                'message': 'Internal server error'
            }
            return jsonify(retJson)

api.add_resource(getUsers, '/getUsers')
api.add_resource(Register, '/register')
api.add_resource(Detect, '/detect')
api.add_resource(Refill, '/refill')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
