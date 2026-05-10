#include <stdio.h>
int main (){
    int sign =1,n=1;
    double t=1,pi,sum=0;
    for (n=1;t>1e-6;n+=2)
    {
        t=1.0/n;
        sum+= sign * t;
        sign =-sign;
    }
    pi = 4 * sum;
    printf("pi=%.7lf",pi);
    return 0;
}