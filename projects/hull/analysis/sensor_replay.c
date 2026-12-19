/* Offline host adapter. Exercise N1 framing, heartbeat, sequencing and
 * position parsing on the output of receiver.c. No radio or serial I/O. */
#include "link.h"
#include <stdio.h>

static bool transfer(n1_link *link, n1_record r,n1_position *p) {
    uint8_t buf[N1_MAX_WIRE];
    n1_reader rx={0};
    n1_record record;
    size_t len=n1_write(buf,&r);
    for(size_t i=0;i<len;i++){
        int status=n1_push(&rx,buf[i],&record);
        if(status<0)return false;
        if(status==1)return n1_accept(link,&record,true,true)&&n1_read_position(p,&record);
    }
    return false;
}

int main(void) {
    n1_link link={0};
    n1_position pos;
    unsigned channel,at,seq=0;
    transfer(&link,(n1_record){1,seq++,0,N1_HEALTH,0,NULL,0},&pos);
    while(scanf("%u %u",&channel,&at)==2){
        uint8_t payload[21];
        for(int i=0;i<21;i++)if(scanf("%2hhx",&payload[i])!=1)return 2;
        if(transfer(&link,(n1_record){1,seq++,at,channel,0,payload,21},&pos)
           &&pos.position_known&&pos.course_known&&pos.speed_known&&pos.speed<1022&&pos.second<60)
            printf("%u %u %lu %ld %ld %u %u %u\n",channel,at,(unsigned long)pos.mmsi,(long)pos.longitude,(long)pos.latitude,pos.speed,pos.course,pos.second);
    }
    return ferror(stdin)||ferror(stdout);
}
