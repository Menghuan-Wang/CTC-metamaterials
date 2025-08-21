# -*- coding: utf-8 -*-
"""
Created on Wed Dec 25 16:02:25 2024

@author: wang_menghuan@shu.edu.cn
"""

# from abaqus
from abaqus import *
from abaqusConstants import *
from caeModules import *
from driverUtils import executeOnCaeStartup
import odbAccess

# from python
import math as m
import numpy as np
import xlwt
import copy
import os

def compute_model(A,B,C,h):
    
    # initiate dataset
    Mdb()
    
    #path='D://abaqus//Temp//Job-one.lck'
    #os.remove(path)
    
    # parameters (SI: mm)--------------------------------------------
    #Spring
    H_z = 40.0
    Spring_r = 1.0
    Whole_r = 20.0
    
    Spring_A = B*m.pi/2 
    Spring_n = C
    Curl = A
    
    #Spring in xoy plane
    Spring_StartToEnd=((-Whole_r*m.sin(0.5*Spring_A), 0),
                       (Whole_r*m.sin(0.5*Spring_A), H_z ))
    #print(Spring_StartToEnd)
    x1,y1 = Spring_StartToEnd[0][0], Spring_StartToEnd[0][1]
    x2,y2 = Spring_StartToEnd[1][0], Spring_StartToEnd[1][1]
    z = Whole_r*m.cos(0.5*Spring_A)
    Spring_L = m.sqrt((x2-x1)**2+(y2-y1)**2)
    
    
    y_C_p = m.sqrt((0.5*Spring_L)**2-(Whole_r*m.sin(0.5*Spring_A))**2)
    C_p = (0.0, y_C_p)
    A_p = (0.0, C_p[1]-0.5*Spring_L)
    B_p = (0.0, C_p[1]+0.5*Spring_L)
    D_p = (-Curl*0.5*Spring_L, A_p[1]+Spring_L/3.0)
    E_p = (Curl*0.5*Spring_L, B_p[1]-Spring_L/3.0)
    
    
    # Rectangle
    Rec_h = 2.0
    SR_edge = 3.0
    Canvas = 100.0
    
    # Material
    rho = 1110e-12
    E = 2280
    mu = 0.44
    
    # Mesh ~~~~~~~~~~~~~~~~~~~~~
    Mesh_size = 0.6
    Integral_node = 8
    Element_Part = 0.001

    # Load ---------------------
    displace_load = 0.4

    #---------------------------
    # model setting
    M = mdb.models['Model-1']
    a = M.rootAssembly
    
    #--------------------------------------------------------------
    #Sweep path  
    sweep = M.ConstrainedSketch(name='__sweep__', 
                                sheetSize = Canvas,
                                transform = (1,0,0,
                                             0,1,0,
                                             0,0,1,
                                             0,0,-A_p[1]+z))
    sweep.setPrimaryObject(option=STANDALONE)
    sweep.Spline(points=(A_p, 
                         D_p, 
                         E_p, 
                         B_p))
    
    sweep.unsetPrimaryObject()
    
    #Section shape
    section = M.ConstrainedSketch(name='__section__', 
                                  sheetSize = Canvas)
    g, v = section.geometry, section.vertices
    section.setPrimaryObject(option=SUPERIMPOSE)
    section.ConstructionLine(point1=(-0.5*Canvas, 0.0), 
                             point2=(0.5*Canvas, 0.0))
    section.ConstructionLine(point1=(0.0, -0.5*Canvas), 
                             point2=(0.0, 0.5*Canvas))
    
    
    #Circular section
    section.CircleByCenterPerimeter\
        (center=A_p, 
         point1=(Spring_r, A_p[1]))
    
    section.CoincidentConstraint(entity1=v[1], 
                                 entity2=g[2], 
                                 addUndoState=False)
    section.CoincidentConstraint(entity1=v[0], 
                                 entity2=g[2], 
                                 addUndoState=False)
    
    p = M.Part(name='Spring', 
               dimensionality=THREE_D, 
               type=DEFORMABLE_BODY)
    p.BaseSolidSweep(sketch=section, 
                     path=sweep)
    
    del M.sketches['__section__']
    del M.sketches['__sweep__']
    
    
    # Spring enter assemble
    a.DatumCsysByDefault(CARTESIAN)
    p = M.parts['Spring']
    a.Instance(name='Spring-0', 
               part=p, 
               dependent=ON)

    
    theta = m.asin(Whole_r*m.sin(0.5*Spring_A)/(0.5*Spring_L))*180/m.pi
    a.rotate(instanceList=('Spring-0', ), 
             axisPoint=(0.0, y_C_p, 0.0), 
             axisDirection=(0.0, 0.0, -1.0), 
             angle=theta)
    
    
    
    a.RadialInstancePattern(instanceList=('Spring-0', ), 
                            point=(0.0, 0.0, 0.0), 
                            axis=(0.0, 1.0, 0.0), 
                            number=int(Spring_n), 
                            totalAngle=360.0)
    
    
    # assemble merge
    assembly="a.instances['Spring-0'],"
    for i in range(2,int(Spring_n+1)):
        assemble_parts="a.instances['Spring-0-rad-"+'%s'%i+"'],"
        assembly=assembly+assemble_parts
    
    a.InstanceFromBooleanMerge(name='Spring', 
                               instances=(tuple(eval(assembly))), 
                               originalInstances=SUPPRESS, 
                               domain=GEOMETRY)
    
    
    
    #--------------------------------------------------------------
    # rectangle
    s = M.ConstrainedSketch(name='__profile__', 
                            sheetSize = Canvas,
                            transform=(0,0,1,
                                       1,0,0,
                                       0,1,0,
                                       0,-0.5*Rec_h,0))
    s.setPrimaryObject(option=STANDALONE)
    s.rectangle(point1=(-Whole_r-SR_edge, -Whole_r-SR_edge), 
                point2=(Whole_r+SR_edge, Whole_r+SR_edge))
    p = M.Part(name='Rectangle', 
               dimensionality=THREE_D, 
               type=DEFORMABLE_BODY)
    p.BaseSolidExtrude(sketch=s, 
                       depth=Rec_h)
    s.unsetPrimaryObject()
    del M.sketches['__profile__']
    
    
    # Rectangle enter assemble
    a.Instance(name='Rectangle-1', 
               part=p, 
               dependent=ON)
    
    
    # Linear array
    a.LinearInstancePattern(instanceList=('Rectangle-1', ), 
                            direction1=(0.0, 1.0, 0.0), 
                            direction2=(0.0, 1.0, 0.0), #invalid 
                            number1=2, 
                            number2=1, #invalid 
                            spacing1=H_z, 
                            spacing2=2.0)   #invalid
    
    # merge external
    a.InstanceFromBooleanMerge\
        (name='External', 
         instances=(a.instances['Spring-1'], 
                    a.instances['Rectangle-1'], 
                    a.instances['Rectangle-1-lin-2-1'], ), 
         originalInstances=SUPPRESS,
         domain=GEOMETRY)

    
    # Set ------------------------------------------------------------
    # Rotation Angle
    p = M.parts['External']
    set_x0 = -Whole_r-SR_edge
    set_x1 = Whole_r+SR_edge
    set_h = H_z+0.5*Rec_h
    
    v = p.vertices
    verts = v.findAt(((set_x1, set_h, set_x1), ), 
                     ((set_x0, set_h, set_x1), ))
    p.Set(vertices=verts, 
          name='Set-twist')
    
    # RF
    f = p.faces
    faces = f.findAt(((0.0, set_h, 0.0), ))
    p.Set(faces=faces, 
          name='Set-top-rf')


    
    # Material----------------------------------------------------------- 
    M.Material(name='IP-S')
    M.materials['IP-S'].Density(table=((rho, ), ))
    M.materials['IP-S'].Elastic(table=((E, mu), ))

    # Material section
    M.HomogeneousSolidSection(name='Section-1', 
                              material='IP-S', 
                              thickness=None)
    p = M.parts['External']
    c = p.cells
    cells = c[0:len(c)]
    region = p.Set(cells=cells, 
                   name='Set-1')
    
    # material section assign
    p.SectionAssignment(region=region, 
                        sectionName='Section-1', 
                        offset=0.0, 
                        offsetType=MIDDLE_SURFACE, 
                        offsetField='', 
                        thicknessAssignment=FROM_SECTION)
    
    # Step (static) ----------------------------------------------------
    M.StaticStep(name='Step-static', 
                 previous='Initial', 
                 nlgeom=ON)
    
    M.fieldOutputRequests['F-Output-1'].setValues\
        (variables=('S', 'U', 'RF', 'COORD'))
    
    
    # Load -------------------------------------------------------------
    # fixed bottom
    f = a.instances['External-1'].faces
    faces = f.findAt(((0.0, -0.5*Rec_h, 0.0), ))
    region = a.Set(faces=faces, 
                   name='Set-2')
    M.EncastreBC(name='Bottom_load', 
                 createStepName='Step-static', 
                 region=region, 
                 localCsys=None)


    # load at top plane
    f = a.instances['External-1'].faces
    faces = f.findAt(((0.0, H_z+0.5*Rec_h, 0.0), ))
    region = a.Set(faces=faces, 
                   name='Set-3')
    M.DisplacementBC(name='Top_load', 
                     createStepName='Step-static', 
                     region=region, 
                     u1=UNSET, u2=-displace_load, u3=UNSET, 
                     ur1=UNSET, ur2=UNSET, ur3=UNSET, 
                     amplitude=UNSET, 
                     fixed=OFF, 
                     distributionType=UNIFORM, 
                     fieldName='', 
                     localCsys=None)
    
    try:
        # Mesh_size=Mesh_size-0.05
        # Mesh ------------------------------------------------------------
        p = M.parts['External']
        p.seedPart(size = Mesh_size, 
                   deviationFactor = 0.1, 
                   minSizeFactor = 0.1)
        
        c = p.cells
        pickedRegions = c[0:len(c)]
        p.setMeshControls(regions=pickedRegions, 
                          elemShape=TET, 
                          technique=FREE)
        elemType = mesh.ElemType\
            (elemCode=eval('C3D'+'%s'%Integral_node+'R'), 
             elemLibrary=STANDARD)
        p.setElementType(regions=(pickedRegions,), 
                         elemTypes=(elemType, ))
        
        p.generateMesh()
        
        e=p.elements
        
        if len(e)<100:
            raise Exception('wrong')
        
        
    except:
        
        Mesh_size=Mesh_size-0.01 
        print('*'*10+'change mesh size'+'%s'%Mesh_size+'*'*10)
        # Mesh ------------------------------------------------------------
        p.seedPart(size = Mesh_size, 
                   deviationFactor = 0.1, 
                   minSizeFactor = 0.1)
        
        c = p.cells
        pickedRegions = c[0:len(c)]
        p.setMeshControls(regions=pickedRegions, 
                          elemShape=TET, 
                          technique=FREE)
        elemType = mesh.ElemType\
            (elemCode=eval('C3D'+'%s'%Integral_node+'R'), 
             elemLibrary=STANDARD)
        p.setElementType(regions=(pickedRegions,), 
                         elemTypes=(elemType, ))
        
        p.generateMesh()
        
        sheet.write(h,8,'mesh_-0.1')
    
    
    
    try:    
        # Job
        Job_name='Job-one'
        mdb.Job(name=Job_name, 
                model='Model-1')
        
        mdb.jobs[Job_name].submit()
        mdb.jobs[Job_name].waitForCompletion()
        
        
        # Post processing
        # Angle 
        odb = odbAccess.openOdb(path='D:/abaqus/Temp/Job-one.odb',
                                readOnly = True)
        root = odb.rootAssembly
        lastFrame=odb.steps.values()[-1].frames[-1]
        
        coord=lastFrame.fieldOutputs['COORD']
        
        nodeset=root.instances['EXTERNAL-1'].nodeSets['SET-TWIST']
        u = coord.getSubset(region=nodeset).values[0].data
        v = coord.getSubset(region=nodeset).values[1].data
        x1, z1 = v[0], v[2]
        x2, z2 = u[0], u[2]
        angle = m.atan((z2-z1)/(x1-x2))*180/m.pi
        print('Rotation_Angle:', angle)
        
        # Mises stress
        coord=lastFrame.fieldOutputs['S']
        Mises = coord.values
    
        all_element=[]
        for value in Mises:
            all_element.append(value.mises)
    
        t = copy.deepcopy(all_element)
        max_number = []
        for _ in range(int(Element_Part*len(Mises))):
            number = max(t)
            index = t.index(number)
            t[index] = 0
            max_number.append(number)
    
        #print(max_number)
        Max_Mises = np.mean(max_number)
        print('Max_Mises (Mpa):', Max_Mises)
        
        
        #RF and effective Young
        coord=lastFrame.fieldOutputs['RF']
        nodeset=root.instances['EXTERNAL-1'].nodeSets['SET-TOP-RF']
    
        rf=coord.getSubset(region=nodeset)
    
        all_rf=[]
        for i in range(len(rf.values)):
            all_rf.append(rf.values[i].data[1])
    
        #print(np.sum(all_rf))
    
        top_area = 4*(Whole_r+SR_edge)**2
        RF_stress = -1000*np.sum(all_rf)/top_area
        print('RF_stress (KPa)', RF_stress)
        
        E = RF_stress*(H_z+Rec_h)/(displace_load*1000)
        print('Effective E (MPa):', E)
        
    
    
        #write excel
        test = [A, B, C, angle, Max_Mises, RF_stress, E]
        for i,j in zip(list(range(len(test))),test):
            sheet.write(h,i,j)
        workbook.save('Another_2_0.xlsx')
    except:
        #Mdb()
        test = [A, B, C, 'wrong', 'wrong', 'wrong', 'wrong']
        for i,j in zip(list(range(len(test))),test):
            sheet.write(h,i,j)
        workbook.save('Another_2_0.xlsx')

if __name__=="__main__":
    
    # ~~Excel~title~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    workbook = xlwt.Workbook(encoding='utf-8')
    sheet = workbook.add_sheet('sheet')
    sheet_outfit=['Curl','Spring_A','Spring_n',
                  'Rotation_Angle','SCD(MPa)','RF_stress(KPa)','E(MPa)']
    #,'Rotation_Angle','Max_Mises(KPa)'
    for i,j in zip(list(range(len(sheet_outfit))),
                    sheet_outfit):
        sheet.write(0,i,j)
    workbook.save('Another_2_0.xlsx')
    
    #~~Compute~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    
    #curl=[i/100.00 for i in range(-36,37,2)]
    #Spring_A=[i/100.00 for i in range(-10,51,2)]
    # curl=[-0.4,-0.35,-0.3,-0.25,-0.2,-0.15,-0.1,-0.05,
    #       0.0,0.05,0.1,0.15,0.2,0.25,0.3,0.35,0.4]
    # Spring_A=[-0.5,-0.45,-0.4,-0.35,-0.3,-0.25,-0.2,-0.15,-0.1,-0.05,
    #           0.0,0.05,0.1,0.15,0.2,0.25,0.3,0.35,0.4,0.45,0.5]
    # Spring_n = [4]
    


    
    Compute_number = len(curl)*len(Spring_A)*len(Spring_n)
    
    h=1
    for C in Spring_n:
        for B in Spring_A:
            for A in curl: 
                print('*'*30+'%s'%h+'*%s'%Compute_number+'*'*30)
                print('Spring_n=%s'%C+'   Spring_A=%s'%B+'   curl=%s'%A)
                compute_model(A, B, C, h)
                h=h+1