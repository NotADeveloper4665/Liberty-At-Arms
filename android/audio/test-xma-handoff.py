#!/usr/bin/env python3
"""Exercise the production frame assembler/cursor with synthetic packets."""
from pathlib import Path
import os, re, subprocess, sys, tempfile

root = Path(sys.argv[1]).resolve()  # ReXGlue SDK root
source = Path(sys.argv[2]) if len(sys.argv) > 2 else root/'src/audio/xma_context.cpp'
header = Path(sys.argv[3]) if len(sys.argv) > 3 else root/'include/rex/audio/xma/context.h'

def extract(code, name):
    start = re.search(r'^[^\n]+ XmaContext::'+name+r'\(',code,re.M).start()
    end = code.index('\n}',start)+2
    return code[start:end]

s = source.read_text()
names = ['GetInputPacket','FindFrameStart','AdvancePacket','GetPacketNumber',
         'GetCurrentInputBuffer','GetCurrentInputBufferSize','GetAmountOfBitsToRead',
         'GetNextPacket','GetNextPacketReadOffset','SwapInputBuffer','UpdateLoopStatus',
         'GetPacketInfo','ResetDecoderStreamLocked','Decode']
defs = '\n'.join(extract(s,n) for n in names if 'XmaContext::'+n+'(' in s)
body = r'''
#include <cassert>
#include <cstring>
#include <algorithm>
#include <cstdio>
#include <memory>
#include <initializer_list>
#include <vector>
#include "rex/audio/xma/helpers.h"
#include "rex/stream.h"
#define static_assert_size(T,N) static_assert(sizeof(T)==N)
#define SCOPE_profile_cpu_f(...)
#define REXAPU_ERROR(...)
#define assert_always() assert(false)
namespace rex {
namespace memory {
class RingBuffer;
struct Memory {
 std::array<std::vector<uint8_t>,2> sizes;
 uint8_t* TranslatePhysical(uint32_t n) {return sizes.at(n-1).data();}
};
inline void copy_and_swap(uint32_t* dst,const uint32_t* src,size_t n) {
 std::memcpy(dst,src,n*4);
}
}
namespace thread { struct Event {void Set(){}}; inline void Wait(Event*,bool){} }
}
struct AVFrame { int nb_samples=512; uint8_t* data[2]{}; };
struct AVCodecContext { int frame_number=0; };
struct AVPacket {};
void av_frame_unref(AVFrame*) {}
void av_packet_unref(AVPacket*) {}
namespace rex::audio::handoff {
struct Signal {int nonfinite=0, clipped=0;};
enum class Stage {Decoded};
inline bool Enabled(){return false;}
inline uint64_t Clock(){return 0;}
inline void Record(const char*,uint32_t,std::initializer_list<uint64_t>,
                   const char* = nullptr, const Signal* = nullptr){}
inline Signal Inspect(const float* const*,const void*,int,int){return {};}
template<class... Args> void Capture(Args...){}
}
#include "xma_context_for_test.h"
namespace rex::audio {
using stream::BitStream;
const uint32_t XmaContext::kBitsPerPacketHeader;
const uint32_t XmaContext::kOutputMaxSizeBytes;
XmaContext::XmaContext()=default;
XmaContext::~XmaContext()=default;
int XmaContext::GetSampleRate(int id){return kIdToSampleRate[id];}
int XmaContext::PrepareDecoder(int,bool){return 0;}
void XmaContext::ConvertFrame(const uint8_t**,bool,uint8_t*){}
std::vector<int> pcm_fixture; // Exact packet bits presented to the codec, before PCM.
void XmaContext::PreparePacket(uint32_t size,uint32_t padding) {
 pcm_fixture.clear();
 for (uint32_t i=padding;i<padding+size;++i)
   pcm_fixture.push_back((xma_frame_[1+i/8]>>(7-i%8))&1);
}
bool XmaContext::DecodePacket(AVCodecContext*,const AVPacket*,AVFrame*){return true;}
'''
fixtures = r'''
}
using namespace rex::audio;
constexpr uint32_t PacketBits=16384;
void bits(uint8_t* packet,unsigned offset,unsigned length,unsigned value) {
 for(unsigned i=0;i<length;++i) {
  const unsigned b=offset+i; const uint8_t mask=0x80>>(b%8);
  packet[b/8]=(packet[b/8]&~mask)|(((value>>(length-1-i))&1)?mask:0);
 }
}
void packet_header(uint8_t* packet,unsigned first,unsigned skip) {
 bits(packet,6,15,first-32); packet[3]=skip;
}
struct Case {
 std::array<uint32_t,16> zero{};
 XMA_CONTEXT_DATA d{zero.data()};
 XmaContext ctx;
 rex::memory::Memory m;
 AVFrame avframe;
 AVCodecContext avctx;
 uint8_t fake_audio=0;
 unsigned first, start, tail, target;
 bool pass=true;
 Case(unsigned start_slot,unsigned prefix_bits,bool ready,unsigned next_count=2,
      unsigned target_index=1)
     : first(start_slot),start(PacketBits-prefix_bits),tail(48-prefix_bits),target(target_index) {
  for(auto& v:m.sizes) v.resize(3*2048+8,0);
  d.current_buffer=first;
  d.input_buffer_0_ptr=1;d.input_buffer_1_ptr=2;
  d.input_buffer_0_packet_count=first?next_count:1;
  d.input_buffer_1_packet_count=first?1:next_count;
  d.input_buffer_0_valid=!first||ready;d.input_buffer_1_valid=first||ready;
  d.input_buffer_read_offset=start;
  d.output_buffer_block_count=16;d.output_buffer_valid=1;
  avframe.data[0]=&fake_audio;ctx.av_frame_=&avframe;ctx.av_context_=&avctx;ctx.memory_=&m;
  auto* origin=m.sizes[first].data();
  auto* wrong=m.sizes[!first].data();
  auto* next=wrong+target*2048;
  packet_header(origin,start,target);
  packet_header(wrong,32,0);
  packet_header(next,32+tail,0);
  bits(next,32+tail,15,64);
  for(unsigned i=0;i<48;++i) {
   unsigned bit=i<15?((48>>(14-i))&1):((i+1)%3==0);
   if(i<prefix_bits) bits(origin,start+i,1,bit);
   else bits(next,32+i-prefix_bits,1,bit);
  }
 }
 void check(bool ok,const char* detail) { if(!ok) {pass=false; std::printf("  FAIL: %s\n",detail);} }
 void decoded() {
  check(pcm_fixture.size()==48,"one complete 48-bit frame submitted");
  if(pcm_fixture.size()==48) {
   for(unsigned i=0;i<48;++i) {
    unsigned bit=i<15?((48>>(14-i))&1):((i+1)%3==0);
    if(pcm_fixture[i]!=int(bit)){check(false,"submitted codec bytes match original payload");break;}
   }
  }
  check(d.error_status==0,"no decode error");
  check(d.current_buffer==!first,"cursor advances to alternate slot");
  check(d.input_buffer_read_offset==target*PacketBits+32+tail,"cursor advances to correct alternate frame");
 }
};
int main() {
 unsigned failures=0;
 for(unsigned slot:{0u,1u}) {
  for(unsigned prefix:{8u,24u}) {
   for(unsigned target:{0u,1u}) {
    for(bool ready:{true,false}) {
     std::printf("slot=%u remaining=%u target=%u ready=%d\n",slot,prefix,target,ready);
     Case c(slot,prefix,ready,2,target);
     pcm_fixture.clear();
     c.ctx.Decode(&c.d);
     if(!ready) {
      c.check(pcm_fixture.empty()&&c.d.error_status==0,"late continuation does not decode or set an error");
      c.check(!c.d.IsInputBufferValid(slot),"guest may reuse origin");
      c.m.sizes[slot][2047]=0xff;
      if(slot) c.d.input_buffer_1_valid=1; else c.d.input_buffer_0_valid=1;
      c.ctx.Decode(&c.d);
      c.check(pcm_fixture.empty()&&c.d.error_status==0,"wrong slot refill cannot act as continuation");
      if(slot) c.d.input_buffer_0_valid=1; else c.d.input_buffer_1_valid=1;
      c.ctx.Decode(&c.d);
     }
     c.decoded();
     failures+=!c.pass;
    }
   }
  }
 }
 {
  Case c(0,24,true,1);
  pcm_fixture.clear(); c.ctx.Decode(&c.d);
  c.check(pcm_fixture.empty()&&c.d.error_status==4,"out of range alternate index rejected");
  failures+=!c.pass;
 }
 {
  Case c(0,8,false);
  pcm_fixture.clear(); c.ctx.Decode(&c.d); c.ctx.ResetDecoderStreamLocked();
  c.d.input_buffer_1_valid=1;
  c.ctx.Decode(&c.d);
  c.check(pcm_fixture.size()==64,"reset discards prefix; next standalone frame decodes");
  failures+=!c.pass;
 }
 {
  Case c(0,24,false);
  pcm_fixture.clear();
  c.d.loop_count=1;c.d.loop_start=32;c.d.loop_end=c.start;c.d.loop_subframe_end=3;
  c.ctx.Decode(&c.d);
  c.check(c.d.input_buffer_0_valid&&c.d.input_buffer_read_offset==c.start&&
          !c.d.error_status&&pcm_fixture.empty(),"split loop end retains origin while waiting");
  c.d.input_buffer_1_valid=1;
  c.ctx.Decode(&c.d);
  c.check(pcm_fixture.size()==48&&c.d.current_buffer==0&&
          c.d.input_buffer_read_offset==32&&c.d.loop_count==0,"split loop end decodes then rewinds");
  failures+=!c.pass;
 }
 std::printf("%u cases failed\n",failures);
 return failures?1:0;
}
'''
with tempfile.TemporaryDirectory() as d:
    tmp=Path(d)
    h=header.read_text()
    h=re.sub(r'^#include <rex/.*>\n','',h,flags=re.M).replace(' private:', ' public:')
    h=h.replace('#include <array>','#include <array>')
    (tmp/'xma_context_for_test.h').write_text(h)
    bit=(root/'src/core/bit_stream.cpp').read_text()
    bit=re.sub(r'^#include <rex/(assert|types).h>\n','',bit,flags=re.M)
    bit='#include <cassert>\n#include <cstdint>\n#define assert_false(x) assert(!(x))\nnamespace rex {inline uint64_t byte_swap(uint64_t x){return __builtin_bswap64(x);}}\n'+bit
    (tmp/'bit.cpp').write_text(bit)
    (tmp/'test.cpp').write_text('#include <array>\n'+body+defs+'\n'+fixtures)
    result=subprocess.run([os.getenv('CXX','g++'),'-std=c++20','-g','-O1',*os.getenv('XMA_TEST_FLAGS','').split(),
                           '-I'+str(root/'include'),str(tmp/'test.cpp'),str(tmp/'bit.cpp'),'-o',str(tmp/'probe')])
    result.check_returncode()
    sys.exit(subprocess.run([str(tmp/'probe')]).returncode)
