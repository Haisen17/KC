#include <stdio.h>
#define N 10
void yanghui(int a[N][N]);
void printfYH(int a[N][N]);
int main () 
{   int a[N][N];
    yanghui(a);
    printfYH(a);
    return 0;
}

void yanghui(int a[N][N])
{
    int i,j;    
    for (i=0;i<N;i++)
    {
        a[i][0]=1;
        a[i][i]=1;
    }
    for (i=2;i<N;i++)
       for (j=1;j<i;j++)
    {  
         a[i][j]=a[i-1][j]+a[i-1][j-1];
    }
}    

void printfYH(int a[N][N])
{   int i,j;
    for (i=0;i<N;i++){
        for (j=0;j<=i;j++)
        {   
            printf("%d",a[i][j]);
            printf("\n");
        }
    }
}