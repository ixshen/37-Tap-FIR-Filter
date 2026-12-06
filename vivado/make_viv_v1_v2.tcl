# Build + implement a Vivado project for V1 or V2, same flow as fir_base / fir_v3 / fir_v4.
# Usage (Vivado Tcl Console, no project open):
#   set V 1
#   source C:/FPGA/fir_opt_viv/make_viv_v1_v2.tcl
# then repeat with  set V 2
# Requires: the HLS component was PACKAGED first (hls/impl/ip/component.xml exists).

if {![info exists V]} { set V 1 }
if {$V == 1} {
    set IPDIR C:/FPGA/fir_opt_hls/fir_opt_v1/fir_opt_v1/hls/impl/ip
} elseif {$V == 2} {
    set IPDIR C:/FPGA/fir_opt_hls/fir_opt_v2/fir_filter/hls/impl/ip
} else { error "Set V to 1 or 2" }
if {![file exists $IPDIR/component.xml]} {
    error "No packaged IP at $IPDIR - run Package for V$V in Vitis first."
}

set PROJ fir_v$V
set PDIR C:/FPGA/fir_opt_viv/$PROJ

create_project $PROJ $PDIR -part xcku3p-ffva676-3-e
set_property ip_repo_paths $IPDIR [current_project]
update_ip_catalog

# Block design: one fir_filter IP, all ports made external (gives ap_clk_0 etc.)
create_bd_design fir_bd
create_bd_cell -type ip -vlnv [lindex [get_ipdefs -filter {NAME == fir_filter}] 0] fir_filter_0
make_bd_pins_external      [get_bd_cells fir_filter_0]
make_bd_intf_pins_external [get_bd_cells fir_filter_0]
validate_bd_design
save_bd_design
generate_target all [get_files fir_bd.bd]
add_files -norecurse [make_wrapper -files [get_files fir_bd.bd] -top]
set_property top fir_bd_wrapper [current_fileset]

# Same 10 ns clock constraint as the other projects
file mkdir $PDIR/$PROJ.srcs/constrs_1/new
set XDC $PDIR/$PROJ.srcs/constrs_1/new/fir_clock.xdc
set fh [open $XDC w]
puts $fh {create_clock -name fir_clk -period 10.000 [get_ports ap_clk_0]}
close $fh
add_files -fileset constrs_1 $XDC

# Synthesis + implementation
launch_runs impl_1 -jobs 8
wait_on_run impl_1
open_run impl_1

report_timing_summary -file $PDIR/timing_impl.rpt
report_utilization    -file $PDIR/utilization_impl.rpt
report_power          -file $PDIR/power_impl.rpt
puts "DONE: reports written to $PDIR"
