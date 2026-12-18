from pathlib import Path

INP_DIR=Path("yt_semantic_test_set/Vids")
title_dir=[]
for ele in INP_DIR.iterdir():
    if ele.is_file():
        title_dir.append(ele.name)

print("The available videos are :")
print(title_dir)

user_query=""
print("Enter video you want to find")

user_query=input("> ")

if not user_query:
    exit("You have not entered a query")
    
else:
    for ele in title_dir:
        if user_query.lower() in ele.lower():
            print("Video found,",ele )
        else:
            print("Video not found")

    