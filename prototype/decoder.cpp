// maximum-likelihood decoding of a table whose rows and columns must add up
#include <cstdio>
#include <cmath>
#include <cstring>
#include <string>
#include <vector>
#include <algorithm>
#include <cstdint>
using namespace std; const int R=8,C=4,NR=R+1,NC=C+1,N=NR*NC; typedef long long ll;
static uint64_t s0=88172645463325252ULL; inline uint64_t rn(){s0^=s0<<13;s0^=s0>>7;s0^=s0<<17;return s0;} inline double ru(){return (rn()>>11)*(1.0/9007199254740992.0);}
const int VW=5;double Mv[VW][10][10],E[VW][6]; vector<string> rv[N];vector<int> vi[N]; double wt[N];
double rc1(int vw,const string&r,ll v){auto&M=Mv[vw];double ps=E[vw][0],pd=E[vw][1],pi_=E[vw][2],pj=E[vw][3],pt=E[vw][4],pt2=E[vw][5]; if(r.empty()) return 0; if(v<0||v>9999999) return 1e6; char b[16]; int n=sprintf(b,"%lld",v),m=r.size(); double junk=-log(pj)+2.3026*m;
  double best=junk;
  if(n==m){double c=-log(ps);for(int i=0;i<n;i++)c+=M[b[i]-'0'][r[i]-'0'];best=min(best,c);}
  else if(n==m+1){double pre=0;vector<double>suf(m+1,0);for(int i=m-1;i>=0;i--)suf[i]=suf[i+1]+M[b[i+1]-'0'][r[i]-'0'];for(int i=0;i<=m;i++){best=min(best,-log(pd)+log((double)n)+pre+suf[i]);if(i<m)pre+=M[b[i]-'0'][r[i]-'0'];}}
  else if(n==m-1){double pre=0;vector<double>suf(n+1,0);for(int i=n-1;i>=0;i--)suf[i]=suf[i+1]+M[b[i]-'0'][r[i+1]-'0'];for(int i=0;i<=n;i++){best=min(best,-log(pi_)+log((double)m)+2.3026+pre+suf[i]);if(i<n)pre+=M[b[i]-'0'][r[i]-'0'];}
    best=min(best,-log(pt)+2.3026+pre);}
  else if(n==m-2){double pre=0;for(int i=0;i<n;i++)pre+=M[b[i]-'0'][r[i]-'0'];best=min(best,-log(pt2)+4.6052+pre);}
  return best;}
inline double rc(int k,ll v){double c=0;for(size_t i=0;i<rv[k].size();i++)c+=rc1(vi[k][i],rv[k][i],v);return c*wt[k];}
struct St{ll v[N];double c[N];ll dr[NR],dc[NC];};
inline int sg(int j,int C_){return j<C_?1:-1;}
void syn(St&s){for(int i=0;i<NR;i++){s.dr[i]=0;for(int j=0;j<NC;j++)s.dr[i]+=sg(j,C)*s.v[i*NC+j];}for(int j=0;j<NC;j++){s.dc[j]=0;for(int i=0;i<NR;i++)s.dc[j]+=sg(i,R)*s.v[i*NC+j];}}
double pen(const ll*dr,const ll*dc,double lam){ // fewest paper mistakes that explain the leftover imbalance
  int a=0,b=0;ll ur[NR],uc[NC];int na=0,nb=0,m=0;for(int i=0;i<NR;i++)if(dr[i]){ur[na++]=dr[i]*sg(i,R);}for(int j=0;j<NC;j++)if(dc[j])uc[nb++]=dc[j]*sg(j,C);
  bool used[NC]={0};for(int i=0;i<na;i++)for(int j=0;j<nb;j++)if(!used[j]&&ur[i]==uc[j]){used[j]=1;m++;break;} a=na-m;b=nb-m; return lam*(m+max(a,b)+ (a+b>0?0.5*(a+b):0));}
double fc;ll fv;int fk;
double solve(St&best,St s,double lam,int it,double T0){
  syn(s);double rcst=0;for(int k=0;k<N;k++){s.c[k]=rc(k,s.v[k]);rcst+=s.c[k];}double cur=rcst+pen(s.dr,s.dc,lam);best=s;double bc=cur;
  static vector<ll> cand;
  for(int t=0;t<it;t++){double T=T0*pow(0.08/T0,(double)t/it);int k[2];ll nv[2];int m=1;k[0]=rn()%N;int i=k[0]/NC,j=k[0]%NC;
    ll x=s.dr[i]*sg(j,C),y=s.dc[j]*sg(i,R);double u=ru();
    auto dig=[&](int kk,ll v){char b[16];int n=sprintf(b,"%lld",v);int q=rn()%n;int old=b[q];b[q]='0'+rn()%10;return atoll(b);};
    if(u<.35)nv[0]=s.v[k[0]]-x;else if(u<.7)nv[0]=s.v[k[0]]-y;else if(u<.8)nv[0]=dig(k[0],s.v[k[0]]);else if(u<.85&&!rv[k[0]].empty())nv[0]=atoll(rv[k[0]][rn()%rv[k[0]].size()].c_str());
    else{ // move an amount between two cells of one row or column, keeping that line balanced
      m=2;ll d; if(rn()&1){int j2=rn()%NC;if(j2==j)continue;k[1]=i*NC+j2;d=(rn()&1)?-s.dc[j]*sg(i,R):s.dc[j2]*sg(i,R)*sg(j,C)*sg(j2,C)*1;if(!d||(rn()&3)==0)d=dig(k[0],s.v[k[0]])-s.v[k[0]];nv[0]=s.v[k[0]]+d;nv[1]=s.v[k[1]]-d*sg(j,C)*sg(j2,C);}
      else{int i2=rn()%NR;if(i2==i)continue;k[1]=i2*NC+j;d=(rn()&1)?-s.dr[i]*sg(j,C):s.dr[i2]*sg(j,C)*sg(i,R)*sg(i2,R);if(!d||(rn()&3)==0)d=dig(k[0],s.v[k[0]])-s.v[k[0]];nv[0]=s.v[k[0]]+d;nv[1]=s.v[k[1]]-d*sg(i,R)*sg(i2,R);}}
    bool bad=false;for(int q=0;q<m;q++)if(nv[q]<0||nv[q]>9999999||(k[q]==fk&&nv[q]==fv))bad=true;if(bad)continue;
    ll dr[NR],dc[NC];memcpy(dr,s.dr,sizeof dr);memcpy(dc,s.dc,sizeof dc);double nc[2],nr=rcst;
    for(int q=0;q<m;q++){int a=k[q]/NC,b=k[q]%NC;ll d=nv[q]-s.v[k[q]];dr[a]+=sg(b,C)*d;dc[b]+=sg(a,R)*d;nc[q]=rc(k[q],nv[q]);nr+=nc[q]-s.c[k[q]];}
    double e=nr+pen(dr,dc,lam);if(e<=cur||ru()<exp((cur-e)/T)){for(int q=0;q<m;q++){s.v[k[q]]=nv[q];s.c[k[q]]=nc[q];}memcpy(s.dr,dr,sizeof dr);memcpy(s.dc,dc,sizeof dc);rcst=nr;cur=e;if(cur<bc-1e-9){bc=cur;best=s;}}}
  return bc;}
int main(int ac,char**av){double lam=atof(av[1]);int it=atoi(av[2]);int mit=atoi(av[3]);double rho=atof(av[4]);int P;scanf("%d",&P);while(P--){
  for(int w=0;w<VW;w++){for(auto&r:Mv[w])for(double&x:r){scanf("%lf",&x);x=-log(x);}for(double&x:E[w])scanf("%lf",&x);}for(int k=0;k<N;k++){int q;scanf("%d",&q);rv[k].clear();vi[k].clear();for(int i=0;i<q;i++){char b[64];scanf("%63s",b);if(b[0]!='-'){rv[k].push_back(b);vi[k].push_back(i);}}int m=rv[k].size();wt[k]=m?(1+rho*(m-1))/m:1;}
  St z;for(int k=0;k<N;k++)z.v[k]=rv[k].empty()?0:min(9999999LL,atoll(rv[k][0].c_str()));fk=-1;St best,b;double bc=1e18;int hits=0;
  for(int r=0;r<8;r++){double c=solve(b,z,lam,it,4.0);if(c<bc-1e-6){bc=c;best=b;hits=1;}else if(fabs(c-bc)<1e-6)hits++;}
  printf("%f %d",bc,hits);for(int k=0;k<N;k++)printf(" %lld",best.v[k]);
  for(int k=0;k<N;k++){double mg=0;if(mit){fk=k;fv=best.v[k];double m=1e18;for(int r=0;r<3;r++){St q=best;q.v[k]=0==fv?1:0; // start from solution with this cell knocked out
        for(auto&s:rv[k])if(atoll(s.c_str())!=fv){q.v[k]=min(9999999LL,atoll(s.c_str()));break;}m=min(m,solve(b,q,lam,mit,3.0));}mg=m-bc;fk=-1;}printf(" %f",mg);}
  for(int i=0;i<NR;i++)printf(" %lld",best.dr[i]);for(int j=0;j<NC;j++)printf(" %lld",best.dc[j]);puts("");}}
