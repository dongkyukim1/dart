"""
=============================================================================
DART 재무제표 궁극 완벽 분석 시스템
=============================================================================

주요 기능:
1. 다년도 재무제표 비교 분석 (연도별 가로 배치로 비교 쉽게)
2. DART API를 통한 정형화된 재무제표 데이터 조회
3. Document API를 통한 원본 문서 테이블 추출
4. XML 파싱 오류 방지를 위한 3단계 정리 프로세스
5. 주석 상세 내용 자동 추출
6. DART 원본 순서 완벽 유지 (ord 기준)
7. 엑셀 파일로 다양한 형식 출력

Upgrade.py의 개선 사항 통합:
- 불완전한 XML 태그 정리 로직
- BeautifulSoup 이중 파싱 (xml → html.parser)
- 테이블 행/열 길이 불일치 자동 조정
- 모든 테이블 추출 및 DataFrame 변환

작성자: DART 재무제표 분석팀
버전: 3.0 (Upgrade.py 통합)
=============================================================================
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import os
import keyring
import requests as rq
from io import BytesIO
import zipfile
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from bs4 import BeautifulSoup
import warnings
import re
warnings.filterwarnings('ignore')


class DARTFinancialAnalyzer:
    """
    DART 재무제표 궁극 완벽 분석 클래스

    금융감독원 전자공시시스템(DART) API를 활용하여
    재무제표 데이터를 조회, 분석, 엑셀 파일로 출력하는 클래스입니다.

    주요 특징:
    - 다년도 재무제표 가로 비교 (연도를 열로 배치)
    - XML 파싱 오류 방지 3단계 정리 프로세스
    - 주석 상세 자동 추출
    - DART 원본 계정과목 순서 유지 (ord 기반)
    - 불완전한 XML 태그 자동 정리
    - 테이블 행/열 길이 불일치 자동 조정

    Attributes:
        api_key (str): DART API 인증키
        base_url (str): DART API 기본 URL
    """

    def __init__(self, api_key: str = None):
        """
        DARTFinancialAnalyzer 초기화

        Args:
            api_key: DART API 인증키 (없으면 keyring에서 조회)

        Raises:
            ValueError: API 키가 없을 경우
        """
        if api_key:
            self.api_key = api_key
        else:
            # keyring에서 저장된 API 키 조회
            # dart_gui.py의 설정 다이얼로그에서 저장한 키 사용
            self.api_key = keyring.get_password('dart_api_key', 'henry')
            if not self.api_key:
                raise ValueError("API 키가 없습니다. 설정에서 API 키를 입력하세요.")

        self.base_url = "https://opendart.fss.or.kr/api"

    def search_company_code(self, company_name: str) -> Optional[str]:
        """
        기업명으로 고유번호 검색

        DART에 등록된 전체 기업 목록에서 기업명으로 검색하여
        고유번호(corp_code)를 반환합니다.
        정확히 일치하는 기업이 없으면 부분 일치를 찾습니다.
        상장기업을 우선적으로 반환합니다.

        Args:
            company_name: 검색할 기업명 (예: '삼성전자', 'SK하이닉스')

        Returns:
            기업 고유번호 (8자리), 없으면 None

        Raises:
            Exception: 기업 코드 조회 실패 시
        """
        url = f"{self.base_url}/corpCode.xml"
        params = {'crtfc_key': self.api_key}

        response = rq.get(url, params=params)
        if response.status_code != 200:
            raise Exception(f"기업 코드 조회 실패: {response.status_code}")

        zip_file = zipfile.ZipFile(BytesIO(response.content))
        xml_data = zip_file.read('CORPCODE.xml').decode('utf-8')

        soup = BeautifulSoup(xml_data, 'xml')
        companies = soup.find_all('list')

        matches = []
        for company in companies:
            corp_name = company.find('corp_name').text
            stock_code = company.find('stock_code')
            stock_code_text = stock_code.text if stock_code is not None else ''

            if corp_name == company_name:
                corp_code = company.find('corp_code').text
                print(f"✓ 기업 발견: {corp_name} (고유번호: {corp_code}, 종목코드: {stock_code_text})")
                return corp_code

            if company_name in corp_name:
                matches.append({
                    'corp_name': corp_name,
                    'corp_code': company.find('corp_code').text,
                    'stock_code': stock_code_text
                })

        if matches:
            listed = [m for m in matches if m['stock_code']]
            match = listed[0] if listed else matches[0]
            print(f"✓ 기업 발견: {match['corp_name']} (고유번호: {match['corp_code']}, 종목코드: {match['stock_code']})")
            return match['corp_code']

        print(f"✗ '{company_name}' 기업을 찾을 수 없습니다.")
        return None

    def get_financial_statement(self, corp_code: str, year: int,
                                report_code: str = '11011',
                                fs_div: str = 'CFS') -> Optional[pd.DataFrame]:
        """재무제표 데이터 조회"""
        url = f"{self.base_url}/fnlttSinglAcntAll.json"
        params = {
            'crtfc_key': self.api_key,
            'corp_code': corp_code,
            'bsns_year': str(year),
            'reprt_code': report_code,
            'fs_div': fs_div
        }

        response = rq.get(url, params=params)

        if response.status_code != 200:
            print(f"✗ {year}년 재무제표 조회 실패: HTTP {response.status_code}")
            return None

        data = response.json()

        if data['status'] != '000':
            print(f"✗ {year}년 데이터 없음: {data.get('message', '알 수 없는 오류')}")
            return None

        if not data.get('list'):
            print(f"✗ {year}년 재무제표 없음")
            return None

        df = pd.DataFrame(data['list'])
        print(f"✓ {year}년 재무제표 조회 완료: {len(df)}개 항목")

        return df

    def get_rcept_no(self, corp_code: str, year: int, report_code: str = '11011') -> Optional[str]:
        """접수번호 조회 (주석 조회용)"""
        url = f"{self.base_url}/list.json"
        params = {
            'crtfc_key': self.api_key,
            'corp_code': corp_code,
            'bgn_de': f'{year}0101',
            'end_de': f'{year}1231',
            'pblntf_detail_ty': 'A001'  # 사업보고서
        }

        try:
            response = rq.get(url, params=params)
            if response.status_code != 200:
                return None

            data = response.json()
            if data['status'] != '000' or not data.get('list'):
                return None

            return data['list'][0]['rcept_no']
        except:
            return None

    def get_footnote_details(self, rcept_no: str) -> Dict[str, str]:
        """
        주석 상세 정보 조회 (document API 사용)

        DART document API에서 XML 파일을 다운로드하여 주석 정보를 추출합니다.
        XML 파싱 중 발생할 수 있는 불완전한 태그를 정리하여 안정성을 높입니다.

        Args:
            rcept_no: 접수번호

        Returns:
            주석 번호를 키로, 주석 내용을 값으로 하는 딕셔너리
        """
        url = f"{self.base_url}/document.xml"
        params = {
            'crtfc_key': self.api_key,
            'rcept_no': rcept_no
        }

        try:
            # DART API로부터 document 다운로드
            response = rq.get(url, params=params)
            if response.status_code != 200:
                return {}

            # ZIP 파일 압축 해제
            dart_zip = zipfile.ZipFile(BytesIO(response.content))
            file_list = dart_zip.namelist()

            # XML 파일 찾기 (보통 {rcept_no}_{sequence}.xml 형식)
            xml_file = [f for f in file_list if f.endswith('.xml')][0]
            xml_bytes = dart_zip.read(xml_file)

            # 인코딩 시도 (다양한 인코딩 지원)
            # DART XML은 utf-8, euc-kr, cp949 등 다양한 인코딩을 사용할 수 있음
            for encoding in ['utf-8', 'euc-kr', 'cp949']:
                try:
                    xml_data = xml_bytes.decode(encoding)
                    break
                except:
                    continue
            else:
                # 모든 인코딩 실패 시 에러 무시하고 디코딩
                xml_data = xml_bytes.decode('utf-8', errors='ignore')

            # ===== Upgrade.py의 개선된 XML 정리 로직 적용 =====
            # 1단계: 불완전한 태그 제거 (XML 파싱 오류 방지)
            # 예: 파일 끝에 <TD ... 같은 불완전한 태그가 있을 경우 제거
            cleaned_data = re.sub(r'<TD[^>]*$', '', xml_data)
            cleaned_data = re.sub(r'<[A-Z]+[^>]*$', '', cleaned_data)  # 모든 불완전한 태그 제거

            # 2단계: BeautifulSoup으로 XML 파서를 사용하여 구조 정리
            soup = BeautifulSoup(cleaned_data, 'xml')
            corrected_xml = str(soup)

            # 3단계: HTML 파서로 다시 파싱하여 최종 정리
            # HTML 구조로도 적합하게 만들어 파싱 안정성 향상
            soup = BeautifulSoup(corrected_xml, 'html.parser')
            # ===== 개선된 XML 정리 로직 끝 =====

            footnotes = {}

            # 주석 패턴 찾기
            # 재무제표 주석은 "주1", "주 1", "주-1", "주1)" 등 다양한 형식으로 표현됨
            for tag in soup.find_all(['p', 'div', 'td']):
                text = tag.get_text(strip=True)

                # 주석 번호 패턴 매칭 (주1, 주 1, 주-1, 주1), 주27 등)
                if re.match(r'^주\s*[-\s]?\d+[\.:\))]', text):
                    # 주석 번호 추출
                    match = re.match(r'^주\s*[-\s]?(\d+)[\.:\)]', text)
                    if match:
                        note_num = f"주{match.group(1)}"
                        # 주석 내용 추출 (구분자 이후의 텍스트)
                        content = text.split(')', 1)[-1].split('.', 1)[-1].strip()
                        # 의미있는 내용만 저장 (너무 짧은 텍스트 제외)
                        if len(content) > 10:
                            footnotes[note_num] = content[:500]  # 최대 500자

            print(f"  ✓ 주석 {len(footnotes)}개 추출")
            return footnotes

        except Exception as e:
            print(f"  ✗ 주석 추출 실패: {e}")
            return {}

    def get_all_tables_from_document(self, rcept_no: str) -> List[pd.DataFrame]:
        """
        DART document에서 모든 테이블 추출 (Upgrade.py 로직 적용)

        document.xml 파일에 포함된 모든 HTML 테이블을 추출하여 DataFrame 리스트로 반환합니다.
        주석, 재무제표, 기타 표 등 문서 내 모든 표 형식 데이터를 포함합니다.

        Args:
            rcept_no: 접수번호

        Returns:
            DataFrame 리스트 (각 DataFrame은 하나의 테이블)
        """
        url = f"{self.base_url}/document.xml"
        params = {
            'crtfc_key': self.api_key,
            'rcept_no': rcept_no
        }

        try:
            # DART API로부터 document 다운로드
            response = rq.get(url, params=params)
            if response.status_code != 200:
                print(f"  ✗ document 다운로드 실패: HTTP {response.status_code}")
                return []

            # ZIP 파일 압축 해제
            dart_zip = zipfile.ZipFile(BytesIO(response.content))
            file_list = dart_zip.namelist()

            # XML 파일 찾기
            xml_file = [f for f in file_list if f.endswith('.xml')][0]
            xml_bytes = dart_zip.read(xml_file)

            # 인코딩 시도
            for encoding in ['utf-8', 'euc-kr', 'cp949']:
                try:
                    xml_data = xml_bytes.decode(encoding)
                    break
                except:
                    continue
            else:
                xml_data = xml_bytes.decode('utf-8', errors='ignore')

            # ===== Upgrade.py의 XML 정리 로직 =====
            # 1단계: 정규식으로 불완전한 태그 제거
            # XML 파일 끝에 불완전한 태그가 있을 수 있음 (파싱 오류 원인)
            cleaned_data = re.sub(r'<TD[^>]*$', '', xml_data)
            cleaned_data = re.sub(r'<[A-Z]+[^>]*$', '', cleaned_data)

            # 2단계: BeautifulSoup XML 파서로 구조 정리
            # XML 구조를 표준화하고 오류를 자동 수정
            soup = BeautifulSoup(cleaned_data, 'xml')
            corrected_xml = str(soup)

            # 3단계: HTML 파서로 최종 정리
            # HTML 구조로도 해석 가능하게 만들어 안정성 극대화
            soup = BeautifulSoup(corrected_xml, 'html.parser')
            # ===== XML 정리 로직 끝 =====

            # 모든 테이블 찾기
            tables = soup.find_all('table')
            print(f"  ✓ {len(tables)}개 테이블 발견")

            all_dfs = []

            # 각 테이블을 DataFrame으로 변환
            for idx, table in enumerate(tables):
                # 테이블의 모든 행 찾기
                rows = table.find_all('tr')
                if not rows:
                    continue

                # 첫 번째 행을 헤더로 사용
                # th 또는 td 태그 모두 지원
                header_cells = rows[0].find_all(['th', 'td'])
                columns = [col.get_text(strip=True) for col in header_cells]

                # 헤더가 비어있으면 건너뛰기
                if not columns or all(not c for c in columns):
                    continue

                data = []

                # 두 번째 행부터 데이터로 처리
                for row in rows[1:]:
                    cells = row.find_all(['th', 'td'])
                    row_data = [cell.get_text(strip=True) for cell in cells]

                    # ===== Upgrade.py의 데이터 길이 맞춤 로직 =====
                    # 행 데이터 길이와 컬럼 길이가 다를 경우 자동 조정
                    if len(row_data) < len(columns):
                        # 부족한 경우: 빈 문자열로 채우기
                        row_data += [''] * (len(columns) - len(row_data))
                    elif len(row_data) > len(columns):
                        # 초과한 경우: 잘라내기
                        row_data = row_data[:len(columns)]
                    # ===== 데이터 길이 맞춤 로직 끝 =====

                    data.append(row_data)

                # 데이터가 있는 경우에만 DataFrame 생성
                if data:
                    df = pd.DataFrame(data, columns=columns)
                    all_dfs.append(df)

            print(f"  ✓ {len(all_dfs)}개 테이블을 DataFrame으로 변환 완료")
            return all_dfs

        except Exception as e:
            print(f"  ✗ 테이블 추출 실패: {e}")
            return []

    def compare_multi_year(self, company_name: str, years: List[int],
                          output_file: str = None) -> str:
        """다년도 재무제표 비교 분석"""

        print(f"\n{'='*60}")
        print(f"다년도 재무제표 궁극 완벽 분석: {company_name}")
        print(f"분석 연도: {years}")
        print(f"{'='*60}\n")

        # 1. 기업 코드 검색
        corp_code = self.search_company_code(company_name)
        if not corp_code:
            raise ValueError(f"기업 '{company_name}'을 찾을 수 없습니다.")

        # 2. 각 연도별 재무제표 + 주석 수집
        all_year_data = {}
        all_footnotes = {}

        for year in years:
            print(f"\n--- {year}년 재무제표 처리 중 ---")

            df = self.get_financial_statement(corp_code, year)
            if df is not None and not df.empty:
                all_year_data[year] = df

                # 주석 조회
                rcept_no = self.get_rcept_no(corp_code, year)
                if rcept_no:
                    footnotes = self.get_footnote_details(rcept_no)
                    all_footnotes[year] = footnotes
                else:
                    all_footnotes[year] = {}

        if not all_year_data:
            raise ValueError("조회된 재무제표가 없습니다.")

        # 3. 엑셀 파일 생성
        if output_file is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            # 윈도우 파일명에 허용되지 않는 문자 제거
            safe_company = re.sub(r'[\\/:*?"<>|]', '_', company_name)
            filename = f'{safe_company}_재무제표_완벽_{min(years)}-{max(years)}_{timestamp}.xlsx'
            # 기본 저장 위치: 바탕화면
            default_dir = os.path.join(os.path.expanduser('~'), 'Desktop')
            try:
                os.makedirs(default_dir, exist_ok=True)
            except Exception:
                pass
            output_file = os.path.join(default_dir, filename)

        # 절대 경로로 정규화 및 디렉터리 보장
        output_file = os.path.abspath(output_file)
        self._export_to_excel(all_year_data, all_footnotes, output_file, company_name)

        print(f"\n{'='*60}")
        print(f"✓ 완료! 파일 생성: {output_file}")
        print(f"{'='*60}\n")

        return output_file

    def _export_to_excel(self, all_year_data: Dict[int, pd.DataFrame],
                        all_footnotes: Dict[int, Dict],
                        output_file: str, company_name: str):
        """엑셀 파일로 출력 (가로 배치)"""

        # 디렉터리 생성 보장
        out_dir = os.path.dirname(os.path.abspath(output_file))
        if out_dir:
            try:
                os.makedirs(out_dir, exist_ok=True)
            except Exception:
                pass

        with pd.ExcelWriter(output_file, engine='xlsxwriter') as writer:
            workbook = writer.book

            # 포맷 정의
            header_format = workbook.add_format({
                'bold': True,
                'bg_color': '#4472C4',
                'font_color': 'white',
                'border': 1,
                'align': 'center',
                'valign': 'vcenter'
            })

            title_format = workbook.add_format({
                'bold': True,
                'font_size': 14,
                'bg_color': '#D9E1F2',
                'border': 1
            })

            footnote_format = workbook.add_format({
                'font_size': 9,
                'bg_color': '#FFF2CC',
                'text_wrap': True,
                'border': 1,
                'valign': 'top'
            })

            # 1. 요약 시트
            self._create_summary_sheet(writer, all_year_data, header_format)

            # 2. 재무상태표 (가로 배치)
            self._create_horizontal_statement(
                writer, all_year_data, '재무상태표', 'BS',
                header_format, footnote_format
            )

            # 3. 손익계산서 (가로 배치)
            self._create_horizontal_statement(
                writer, all_year_data, '손익계산서', 'IS',
                header_format, footnote_format
            )

            # 4. 현금흐름표 (가로 배치)
            self._create_horizontal_statement(
                writer, all_year_data, '현금흐름표', 'CF',
                header_format, footnote_format
            )

            # 5. 주석상세 (업그레이드)
            self._create_footnote_details(writer, all_footnotes, header_format, footnote_format)

            # 6. 원본 데이터
            for year in sorted(all_year_data.keys()):
                df = all_year_data[year]
                sheet_name = f'{year}년_원본'
                df.to_excel(writer, sheet_name=sheet_name, index=False)

                worksheet = writer.sheets[sheet_name]
                for col_num, value in enumerate(df.columns):
                    worksheet.write(0, col_num, value, header_format)
                    worksheet.set_column(col_num, col_num, 20)

    def _create_summary_sheet(self, writer, all_year_data, header_format):
        """요약 시트"""
        summary_data = {
            '연도': [],
            '재무상태표': [],
            '손익계산서': [],
            '현금흐름표': [],
            '총계': []
        }

        for year in sorted(all_year_data.keys()):
            df = all_year_data[year]
            summary_data['연도'].append(year)
            summary_data['재무상태표'].append(len(df[df['sj_div'] == 'BS']))
            summary_data['손익계산서'].append(len(df[df['sj_div'] == 'IS']))
            summary_data['현금흐름표'].append(len(df[df['sj_div'] == 'CF']))
            summary_data['총계'].append(len(df))

        df_summary = pd.DataFrame(summary_data)
        df_summary.to_excel(writer, sheet_name='요약', index=False)

        worksheet = writer.sheets['요약']
        for col_num, value in enumerate(df_summary.columns):
            worksheet.write(0, col_num, value, header_format)
            worksheet.set_column(col_num, col_num, 18)

    def _create_horizontal_statement(self, writer, all_year_data, statement_name, sj_div,
                                     header_format, footnote_format):
        """재무제표 가로 배치 (연도를 열로)"""

        worksheet = writer.book.add_worksheet(statement_name)
        writer.sheets[statement_name] = worksheet

        # 정렬된 연도 리스트
        years = sorted(all_year_data.keys())

        # 첫 번째 연도 기준으로 순서 확정 (DART 원본 순서 보존)
        first_year = years[0]
        df_base = all_year_data[first_year]
        df_base_filtered = df_base[df_base['sj_div'] == sj_div].copy()

        # 첫 번째 연도의 순서대로 계정과목 리스트 생성
        base_accounts = []
        for idx, row in df_base_filtered.iterrows():
            account_nm = row['account_nm']
            base_accounts.append(account_nm)

        # 다른 연도에만 있는 계정과목 추가 (ord 순서로)
        other_accounts = {}
        for year in years[1:]:
            df_year = all_year_data[year]
            df_filtered = df_year[df_year['sj_div'] == sj_div].copy()

            for idx, row in df_filtered.iterrows():
                account_nm = row['account_nm']
                if account_nm not in base_accounts and account_nm not in other_accounts:
                    other_accounts[account_nm] = row.get('ord', 999999)

        # 다른 연도 계정을 ord 순서로 정렬
        sorted_other = sorted(other_accounts.items(), key=lambda x: x[1])

        # 최종 계정과목 순서: 첫 번째 연도 + 다른 연도(ord순)
        sorted_accounts = [(acc, {}) for acc in base_accounts] + [(acc, {}) for acc, _ in sorted_other]

        if not sorted_accounts:
            return

        # 헤더 작성
        headers = ['계정과목', '주석']
        for year in years:
            headers.append(f'{year}년 당기')
            headers.append(f'{year}년 전기')

        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header, header_format)

        # 데이터 작성 (모든 계정과목 포함)
        row = 1

        for account_nm, account_info in sorted_accounts:
            # 계정과목 작성
            worksheet.write(row, 0, account_nm)

            # 주석 번호 추출
            note_nums = re.findall(r'주\s*[-\s]?\d+|\*+', account_nm)
            note_display = ', '.join(note_nums) if note_nums else ''
            worksheet.write(row, 1, note_display)

            # 각 연도별 금액 작성
            col = 2
            for year in years:
                df_year = all_year_data[year]
                df_year_filtered = df_year[
                    (df_year['sj_div'] == sj_div) &
                    (df_year['account_nm'] == account_nm)
                ]

                if not df_year_filtered.empty:
                    item = df_year_filtered.iloc[0]
                    thstrm = item.get('thstrm_amount', '')
                    frmtrm = item.get('frmtrm_amount', '')
                else:
                    thstrm = ''
                    frmtrm = ''

                worksheet.write(row, col, thstrm)
                worksheet.write(row, col + 1, frmtrm)
                col += 2

            row += 1

        # 열 너비 조정
        worksheet.set_column(0, 0, 50)  # 계정과목
        worksheet.set_column(1, 1, 12)  # 주석
        worksheet.set_column(2, 2 + len(years) * 2, 18)  # 금액

    def _create_footnote_details(self, writer, all_footnotes, header_format, footnote_format):
        """주석 상세 시트 (업그레이드)"""

        worksheet = writer.book.add_worksheet('주석상세')
        writer.sheets['주석상세'] = worksheet

        # 헤더
        headers = ['연도', '주석번호', '주석 상세 내용']
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header, header_format)

        row = 1

        for year in sorted(all_footnotes.keys()):
            footnotes = all_footnotes[year]

            if not footnotes:
                worksheet.write(row, 0, year)
                worksheet.write(row, 1, '-')
                worksheet.write(row, 2, '주석 정보 없음', footnote_format)
                row += 1
                continue

            for note_num in sorted(footnotes.keys(), key=lambda x: int(re.findall(r'\d+', x)[0]) if re.findall(r'\d+', x) else 0):
                note_content = footnotes[note_num]

                worksheet.write(row, 0, year)
                worksheet.write(row, 1, note_num)
                worksheet.write(row, 2, note_content, footnote_format)

                # 행 높이 자동 조정
                worksheet.set_row(row, max(15, len(note_content) // 100 * 15))

                row += 1

        # 열 너비 조정
        worksheet.set_column(0, 0, 10)   # 연도
        worksheet.set_column(1, 1, 15)   # 주석번호
        worksheet.set_column(2, 2, 120)  # 주석내용


# ============================================================================
# 사용 예제
# ============================================================================

if __name__ == "__main__":
    analyzer = DARTFinancialAnalyzer()

    try:
        output_file = analyzer.compare_multi_year(
            company_name='삼성전자',
            years=[2021, 2022, 2023]
        )
        print(f"✓ 분석 완료: {output_file}")
    except Exception as e:
        print(f"✗ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
