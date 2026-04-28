from coze_coding_dev_sdk.fetch import FetchClient

url = "https://coze-coding-project.tos.coze.site/create_attachment/2026-04-28/1831103243233772_df09d6c5fceb73d58b387de34fc3ce1a_%E5%BA%95%E7%A8%BF%E5%A4%8D%E6%A0%B8%E8%AE%BE%E8%AE%A1%E9%83%A8%E4%BB%BD.py?sign=4899448014-93a3114917-0-558f07c79763b4e4f3e11642724fca3fb06c5080ad4a395adb0a8f4384c2d484"

client = FetchClient()

response = client.fetch(url=url)

print(f"Status: {response.status_code}")
print(f"File Type: {response.filetype}")
print("\n" + "="*80)
print("FILE CONTENT:")
print("="*80 + "\n")

text_content = "\n".join(
    item.text for item in response.content if item.type == "text"
)

print(text_content)
