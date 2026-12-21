import time,requests

from xload import Control
import system.core.my_utils as my
class myClass(Control) :

    sel_type = '1'
    buy_type = '2'
    exe_type = True # 실제 실행 / 테스트   
    ord_date = ''
    lst_date = ''
    
    def _auto(self) :
        self.DB = self.db('stocks')
        self.skey = self.DB.store("slack_key")
        self.title= '주식 예약주문 보고'

        self.API = self.load_app_lib('meritz')

        self.my_token   = self.DB.store('api_token')
        self.my_host    = "https://comphys.pythonanywhere.com/api"
        self.my_headers = {'Content-Type':'application/json;charset=UTF-8','Authorization':self.my_token}

        self.cp  = self.API.get_current_price()['현재가격']
        self.upl = round(float(self.cp)*1.18,2)
        self.dnl = round(float(self.cp)*0.82,2)

        time.sleep(1)

    def merge_orders(self,orders):
        merged = {}
        for o in orders:
            key = (o['종목코드'], o['주문일자'], o['매매구분'], o['주문가격'])
            if key in merged:
                total = int(merged[key]['주문수량']) + int(o['주문수량'])
                merged[key]['주문수량'] = str(total)
            else:
                merged[key] = dict(o)  # 원본이 바뀌지 않도록 복사
        return list(merged.values())

    def rse_order_data(self,board) :
        chk_last_date = self.DB.last_date(f"h_{board}_board")
        NS = self.DB.line(f"SELECT add3,r_09,r_17,r_18,r_19,r_20,s_09,s_17,s_18,s_19,s_20,n_09,n_17,n_18,n_19,n_20,r_24,r_25,s_24,s_25,n_24,n_25 FROM h_rseLog_board WHERE add0='{chk_last_date}' LIMIT 1") 
        OD = []
        for key in ['r','s','n'] :
            if int(NS[key+'_17']) :  OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'2','주문수량':NS[key+'_17'],'주문가격':NS[key+'_18']})
            if int(NS[key+'_19']) :  OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'1','주문수량':NS[key+'_19'],'주문가격':NS[key+'_20']})
        
        # 꼬리매도
        if int(NS['r_24']) :  OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'1','주문수량':NS['r_24'],'주문가격':NS['r_25']}) 
        if int(NS['s_24']) :  OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'1','주문수량':NS['s_24'],'주문가격':NS['s_25']}) 
        if int(NS['n_24']) :  OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'1','주문수량':NS['n_24'],'주문가격':NS['n_25']})    

        md = self.merge_orders(OD)
        return md

    def diy_order_data(self,board) :
        ini_data   = self.DB.oneline(f"SELECT add18,add19 FROM h_{board}_board ORDER BY add0 DESC LIMIT 1")
        ini_date = ini_data[0]
        ini_capital = f"{float(ini_data[1]):,.2f}" 
        DIY= self.load_app_lib('diy')
        NS = DIY.get_nextStrategy(ini_date,self.lst_date,ini_capital)

        OD = []
        if int(NS['예정수량'])  : OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'2','주문수량':str(NS['예정수량']),'주문가격':str(NS['예정매가'])})
        if int(NS['예정도수'])  : OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'1','주문수량':str(NS['예정도수']),'주문가격':str(NS['예정도가'])})
        if int(NS['꼬리도수'])  : OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'1','주문수량':str(NS['꼬리도수']),'주문가격':str(NS['꼬리도가'])})
        del NS
        return OD

    def isq_order_data(self) :
        ini_date = '2026-11-20'
        ini_capital = "50,431,20"
        DIY= self.load_app_lib('isq')
        NS = DIY.get_nextStrategy(ini_date,self.lst_date,ini_capital)

        OD = []
        if int(NS['예정수량'])  : OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'2','주문수량':str(NS['예정수량']),'주문가격':str(NS['예정매가'])})
        if int(NS['꼬리도수'])  : OD.append({'종목코드':'SOXL','주문일자':self.ord_date,'매매구분':'1','주문수량':str(NS['꼬리도수']),'주문가격':str(NS['꼬리도가'])})
        del NS
        return OD
    
    def do_my_order(self,key,orders) :

        buy_total = 0.0
        cur_total = float(self.API.get_money_balance()['통합달러'])
        buy_total = sum(float(x.get('주문가격',0))*int(x.get('주문수량'),0) for x in orders if x.get('매매구분') == self.buy_type )

        if  cur_total < buy_total : 
            short = f"{buy_total-cur_total:,.2f}"

        for o in orders :

            if  o['매매구분'] == self.sel_type :
                price = max(float(o['주문가격']),self.dnl)
                if  self.exe_type :
                    rst = self.API.do_real_sell(o['주문수량'],f"{price:.2f}",'32','7')
                    if not rst : 
                        self.log(f"{key} 매도주문 오류 : {rst}")
                        return
                else : print(key,' SOXL 매도 : ',o['주문수량'],f"{price:.2f}",self.ord_date) 
  
            else : 
                if  cur_total > buy_total :
                    price = min(float(o['주문가격']),self.upl)
                    if  self.exe_type :
                        rst = self.API.do_real_buy(o['주문수량'],f"{price:.2f}",'32','7')
                        if not rst : 
                            self.log(f"{key} 매수주문 오류 : {rst}")
                            return
                    else : print(key,' SOXL 매수 : ',o['주문수량'],f"{price:.2f}",self.ord_date) 
                else :
                    self.send_message(f"{key} 예수금 {short} 부족");

            
            time.sleep(0.5)

        self.send_message(f"{self.ord_date} {key} 주문 완료")

# ------------------------------------------------------------------------------------------------------------------
# 예약을 위한 코드임으로 이페이지의 현재 시간(A.today) 기준은 한국시간 기준이다. 
# 이 페이지의 실행은 한국시간 18:00 ~ 22:00 사이에 실행된다고 가정한다. (프리장부터 주문, 예약주문은 정규장부터 적용됨으로 적용시간을 빠르게 하기 위함)
# LOC 예약은 프리타임부터 가능함으로, 10시 예약에서 18시 실시간 주문(LOC)로 변경한다. 2026.10.30일 부터 적용
# ------------------------------------------------------------------------------------------------------------------
A = myClass()
A.exe_type = True

last_date = A.DB.last_date('h_stockHistory_board')
nextStock = my.next_stock_day(last_date,A.DB)
today_kor = my.kor_loc_date('Asia/Seoul')
today_nyk = my.kor_loc_date("US/Eastern")
todayWeek = my.dayofdate(today_kor[0:10])
todayTime = int(today_kor[11:13])

skip = ''
if todayWeek in ['토','일'] : skip = f"{todayWeek}요일 입니다"
if today_nyk[0:10] != nextStock[0] :  skip = "예약 가능 날자가 아닙니다."
if today_kor[0:10] > '2027-09-30' :   skip = 'API 키 갱신이 필요합니다'
if todayTime < 18 and todayTime > 5 : skip = '예약 가능 시간이 아닙니다.' 

if  skip and A.exe_type :
    A.send_message(skip)

else :
    A.lst_date = last_date
    A.ord_date = nextStock[0].replace('-','')
    
    # RSE
    A.API.change_account('01')
    orders = A.rse_order_data('rseLog')
    A.do_my_order('RSE',orders)
    if A.exe_type :
        A.DB.parameter_update('EX070',today_nyk[0:10])

    # DIY
    # A.API.change_account('02')
    # orders = A.diy_order_data('logDIY')
    # A.do_my_order('DIY',orders)
    # if A.exe_type :
    #     A.DB.parameter_update('A0710',today_nyk[0:10])

    # DIV 타계좌로부터 전환을 시도한다. 
    # 시작일자 : 2026.12.07.

    # A.API.change_account('01')
    # orders = A.diy_order_data('logDIV')
    # A.do_my_order('DIV',orders)
    # if A.exe_type :
    #     A.DB.parameter_update('V0710',today_nyk[0:10])

    # LTH
    A.API.change_account('lth')
    # orders = A.diy_order_data('logLTH')
    # 임시적용 중
    orders = [{'종목코드': 'SOXL', '주문일자': A.ord_date, '매매구분': '1', '주문수량': '131', '주문가격': '72.32'}]
    A.do_my_order('LTH',orders)


