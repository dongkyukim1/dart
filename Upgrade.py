import keyring

keyring.set_password('dar_api_key', 'henry', '1777cfefb12752e8c0cb2c71ddf6b4fb78f7496b')
api_key = keyring.get_password('dart_api_key', 'henry')           
rcept_no = '20250311001085'
dart_url = f'''https://opendart.fss.or.kr/api/document.xml?crtfc_key={api_key}
&rcept_no={rcept_no}'''

import requests as rq

dart_response =rq.get(dart_url)
dart_response.headers
dart_response.headers['Content-Disposition']

from io import BytesIO
import zipfile

dart_zip = zipfile.ZipFile(BytesIO(dart_response.content))
dart_zip.namelist()

dart_data = dart_zip.read('20250311001085_00761.xml').decode('utf-8')

# 문제의 일부를 제외하거나 삭제하는 예제
import re

# 문제 부분 이후 또는 그 앞을 제거
cleaned_data = re.sub(r'<TD[^\>]*$', '', dart_data)

import xmltodict
import json
import pandas as pd

from bs4 import BeautifulSoup

soup = BeautifulSoup(cleaned_data, 'xml')  # 사실상 'xml'파서를 사용
corrected_xml = str(soup)

# 이미 corrected_xml이 HTML 구조로도 적합하다면
soup = BeautifulSoup(corrected_xml, 'html.parser')

# 다시 문자열로 변환하면서 xml 형식에 가깝게
corrected_xml_final = str(soup)

import pandas as pd
from bs4 import BeautifulSoup

# 전체 데이터를 문자열로 가정
# corrected_xml_final = '...'  # 이 부분에 XML 문자열이 들어있어요

soup = BeautifulSoup(corrected_xml_final, 'xml')  # xml 파서
tables = soup.find_all('table')  # 모든 표 찾기

all_dfs = []

for idx, table in enumerate(tables):
    rows = table.find_all('tr')
    if not rows:
        continue
    
    header_cells = rows[0].find_all(['th', 'td'])
    columns = [col.get_text(strip=True) for col in header_cells]

    data = []

    for row in rows[1:]:
        cells = row.find_all(['th', 'td'])
        row_data = [cell.get_text(strip=True) for cell in cells]
        
        # 데이터 길이가 columns 길이와 다르면 맞춰줌
        if len(row_data) < len(columns):
            row_data += [''] * (len(columns) - len(row_data))
        elif len(row_data) > len(columns):
            row_data = row_data[:len(columns)]
        
        data.append(row_data)

    df = pd.DataFrame(data, columns=columns)
    all_dfs.append(df)

# 엑셀 파일에 여러 표를 연속된 행에 삽입하는 방식
with pd.ExcelWriter('제무재표_연속_시트.xlsx', engine='xlsxwriter') as writer:
    start_row = 0
    sheet_name = '두루두루'

    for df in all_dfs:
        # 데이터프레임을 지정된 위치에 쓰기
        df.to_excel(writer, sheet_name=sheet_name, startrow=start_row, index=False, header=True)
        # 다음 표는 현재 표 끝에 바로 이어서 쓰기 위해 start_row 업데이트
        start_row += len(df) + 2  # 표 사이에 여백(2행) 추가, 필요에 따라 조절 가능