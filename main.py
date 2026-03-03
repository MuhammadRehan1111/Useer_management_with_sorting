from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, EmailStr
from typing import Optional
import json, os, random, string

app = FastAPI()

USER_FILE = "User_FILE.json"
ANALYSIS_FILE = "ANALYSIS_FILE.json"

# ---------------- LOAD DATA ---------------- #

if os.path.exists(USER_FILE):
    with open(USER_FILE, "r") as f:
        users = json.load(f)
else:
    users = {}

if os.path.exists(ANALYSIS_FILE):
    with open(ANALYSIS_FILE, "r") as f:
        analysis_data = json.load(f)
else:
    analysis_data = {}


# ---------------- MODEL ---------------- #

class User(BaseModel):
    name: str
    email: EmailStr
    text: str


# ---------------- CREATE USER ---------------- #

@app.post("/user", status_code=201)
def create_user(user: User):

    words = user.text.strip().split()

    if len(words) < 1 or len(words) > 200:
        raise HTTPException(status_code=400, detail="Text must be 1 to 200 words")

    while True:
        new_id = str(random.randint(1000, 9999))
        if new_id not in users:
            break

    word_count = len(words)
    uppercase_count = sum(1 for c in user.text if c.isupper())
    special_char_count = sum(1 for c in user.text if c in string.punctuation)

    user_dict = {
        "id": int(new_id),
        "name": user.name,
        "email": user.email,
        "text": user.text
    }

    analysis_dict = {
        "id": int(new_id),
        "user_id": int(new_id),
        "text": user.text,
        "analysis": {
            "word_count": word_count,
            "uppercase_count": uppercase_count,
            "special_char": special_char_count
        }
    }

    users[new_id] = user_dict
    analysis_data[new_id] = analysis_dict

    with open(USER_FILE, "w") as f:
        json.dump(users, f, indent=4)

    with open(ANALYSIS_FILE, "w") as f:
        json.dump(analysis_data, f, indent=4)

    return {
        "status": "success",
        "user": user_dict,
        "analysis": analysis_dict
    }


# ---------------- GET USERS (Pagination + Sorting) ---------------- #

@app.get("/users")
def get_users(
    limit: int = Query(10, gt=0),
    offset: int = Query(0, ge=0),
    sort: str = Query("asc")
):

    if sort not in ["asc", "desc"]:
        raise HTTPException(status_code=400, detail="Invalid sort value")

    user_list = list(users.values())

    reverse = True if sort == "desc" else False

    sorted_users = sorted(
        user_list,
        key=lambda x: x["id"],
        reverse=reverse
    )

    total = len(sorted_users)

    if offset >= total:
        return {
            "status": "success",
            "total": total,
            "limit": limit,
            "offset": offset,
            "data": []
        }

    paginated_users = sorted_users[offset: offset + limit]

    return {
        "status": "success",
        "total": total,
        "limit": limit,
        "offset": offset,
        "data": paginated_users
    }


# ---------------- USER ANALYSIS (Filter + Sort + Pagination) ---------------- #

@app.get("/users/{user_id}/analyses")
def get_user_analysis(
    user_id: int,
    limit: int = Query(10, gt=0),
    offset: int = Query(0, ge=0),
    sort: str = Query("asc"),
    min_words: Optional[int] = Query(None, ge=0)
):

    if str(user_id) not in users:
        raise HTTPException(status_code=404, detail="User not found")

    if sort not in ["asc", "desc"]:
        raise HTTPException(status_code=400, detail="Invalid sort value")

    if str(user_id) not in analysis_data:
        raise HTTPException(status_code=404, detail="Analysis not found")

    analyses = [analysis_data[str(user_id)]]

    # -------- FILTER -------- #
    if min_words is not None:
        analyses = [
            a for a in analyses
            if a["analysis"]["word_count"] >= min_words
        ]

    reverse = True if sort == "desc" else False

    sorted_analyses = sorted(
        analyses,
        key=lambda x: x["id"],
        reverse=reverse
    )

    total = len(sorted_analyses)

    if offset >= total:
        return {
            "status": "success",
            "total": total,
            "limit": limit,
            "offset": offset,
            "data": []
        }

    paginated_data = sorted_analyses[offset: offset + limit]

    return {
        "status": "success",
        "total": total,
        "limit": limit,
        "offset": offset,
        "data": paginated_data
    }


# ---------------- ALL ANALYSES (Global Filter Endpoint) ---------------- #

@app.get("/analyses")
def get_all_analyses(
    limit: int = Query(10, gt=0),
    offset: int = Query(0, ge=0),
    sort: str = Query("asc"),
    min_words: Optional[int] = Query(None, ge=0)
):

    if sort not in ["asc", "desc"]:
        raise HTTPException(status_code=400, detail="Invalid sort value")

    analyses = list(analysis_data.values())

    # -------- FILTER -------- #
    if min_words is not None:
        analyses = [
            a for a in analyses
            if a["analysis"]["word_count"] >= min_words
        ]

    reverse = True if sort == "desc" else False

    sorted_analyses = sorted(
        analyses,
        key=lambda x: x["id"],
        reverse=reverse
    )

    total = len(sorted_analyses)

    if offset >= total:
        return {
            "status": "success",
            "total": total,
            "limit": limit,
            "offset": offset,
            "data": []
        }

    paginated_data = sorted_analyses[offset: offset + limit]

    return {
        "status": "success",
        "total": total,
        "limit": limit,
        "offset": offset,
        "data": paginated_data
    }


# ---------------- DELETE USER ---------------- #

@app.delete("/users/{user_id}")
def delete_user(user_id: int):

    if str(user_id) not in users:
        raise HTTPException(status_code=404, detail="User not found")

    deleted_user = users[str(user_id)]

    del users[str(user_id)]

    if str(user_id) in analysis_data:
        del analysis_data[str(user_id)]

    with open(USER_FILE, "w") as f:
        json.dump(users, f, indent=4)

    with open(ANALYSIS_FILE, "w") as f:
        json.dump(analysis_data, f, indent=4)

    return {
        "status": "success",
        "message": "User deleted",
        "deleted_data": deleted_user
    }
